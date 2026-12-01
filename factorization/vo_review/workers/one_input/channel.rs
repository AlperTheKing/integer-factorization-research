// Move only accepted numerical rows between the two fixed-fixture passes.
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{sync_channel, Receiver, SyncSender};
use std::{mem, slice, thread};

#[repr(C)]
#[derive(Clone, Copy)]
struct PacketRow {
    lo: u64, hi: u64,
    lp1: u32, lp2: u32, poly: u32, pos: u32, neg: u32,
    offset: u32, len: u32,
}
#[derive(Default)]
struct Family {
    id: i32,
    rows: Vec<PacketRow>,
    factors: Vec<u32>,
}
struct Producer<'a> {
    tx: SyncSender<Family>,
    stop: &'a AtomicBool,
    family: Family,
}
struct Consumer {
    rx: Receiver<Family>,
    current: Family,
}

extern "C" {
    fn fixture_pass(idx: i32, role: i32, ctx: *mut c_void, channel: *mut c_void) -> Words;
    fn fixture_retry(idx: i32, ctx: *mut c_void) -> Words;
}

#[no_mangle]
unsafe extern "C" fn family_cancelled(state: *mut c_void) -> i32 {
    let worker = &*(state as *const Producer);
    worker.stop.load(Ordering::Relaxed) as i32
}
#[no_mangle]
unsafe extern "C" fn family_emit(state: *mut c_void, row: *const PacketRow, factors: *const u32) {
    let packet = &mut (*(state as *mut Producer)).family;
    let mut record = *row;
    record.offset = packet.factors.len().try_into().expect("family offset");
    packet.factors.extend_from_slice(slice::from_raw_parts(factors, record.len as usize));
    packet.rows.push(record);
}
#[no_mangle]
unsafe extern "C" fn family_finish(state: *mut c_void, id: i32) -> i32 {
    let worker = &mut *(state as *mut Producer);
    let mut packet = mem::take(&mut worker.family);
    packet.id = id;
    worker.tx.send(packet).is_ok() as i32
}
#[no_mangle]
unsafe extern "C" fn family_receive(state: *mut c_void, id: i32, rows: *mut *const PacketRow,
                                   factors: *mut *const u32) -> i32 {
    let caller = &mut *(state as *mut Consumer);
    let Ok(packet) = caller.rx.recv() else { return -1 };
    if packet.id != id { return -1; }
    caller.current = packet;
    *rows = caller.current.rows.as_ptr();
    *factors = caller.current.factors.as_ptr();
    caller.current.rows.len().try_into().expect("family size")
}
thread_local! { static HELPER_CTX: Cell<*mut c_void> = const { Cell::new(ptr::null_mut()) }; }

unsafe fn compute(idx: i32, cap: u32, ctx: *mut c_void) -> Words {
    if cap == 1 { return fixture_pass(idx,0,ctx,ptr::null_mut()); }
    let second = HELPER_CTX.with(|slot| {
        if slot.get().is_null() { slot.set(vo_ctx208_create()); }
        slot.get()
    });
    if second.is_null() { return Words([0;4]); }
    // The caller owns ctx; the helper has exclusive use of this second context until join.
    let helper_address = second as usize;
    let stop = AtomicBool::new(false);
    let (tx,rx) = sync_channel(0);
    thread::scope(|scope| {
        let flag = &stop;
        let handle = scope.spawn(move || {
            let mut producer = Producer { tx, stop:flag, family:Family::default() };
            fixture_pass(idx,2,helper_address as *mut c_void,(&mut producer as *mut Producer).cast());
        });
        let mut consumer = Consumer {rx,current:Family::default()};
        let factor = fixture_pass(idx,1,ctx,(&mut consumer as *mut Consumer).cast());
        stop.store(true,Ordering::Relaxed);
        drop(consumer);
        handle.join().expect("fixed family worker");
        factor
    })
}
