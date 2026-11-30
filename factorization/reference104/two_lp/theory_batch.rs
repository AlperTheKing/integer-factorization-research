//! Recover unknown bounded exterior factors by a block product/remainder tree.
//! stdin (tab separated): stream, seq, P, L, R, completely stripped residual in hex.
use std::collections::HashSet;
use std::io::{self,BufRead};
use std::os::raw::{c_int,c_ulong};

#[repr(C)]
struct Gmp { alloc:c_int, size:c_int, limbs:*mut c_ulong }
#[link(name="gmp")]
extern "C" {
    fn __gmpz_init_set_ui(z:*mut Gmp,x:c_ulong);
    fn __gmpz_clear(z:*mut Gmp);
    fn __gmpz_mul(z:*mut Gmp,x:*const Gmp,y:*const Gmp);
    fn __gmpz_mod(z:*mut Gmp,x:*const Gmp,y:*const Gmp);
    fn __gmpz_fdiv_ui(z:*const Gmp,r:c_ulong)->c_ulong;
    fn __gmpz_get_ui(z:*const Gmp)->c_ulong;
}
struct Z(Gmp);
impl Z {
    fn word(x:u64)->Self {
        let mut z=Gmp{alloc:0,size:0,limbs:std::ptr::null_mut()};
        unsafe {__gmpz_init_set_ui(&mut z,x);}
        Self(z)
    }
    fn product(a:&Self,b:&Self)->Self {
        let mut out=Self::word(0);
        unsafe {__gmpz_mul(&mut out.0,&a.0,&b.0);}
        out
    }
    fn remainder(a:&Self,b:&Self)->Self {
        let mut out=Self::word(0);
        unsafe {__gmpz_mod(&mut out.0,&a.0,&b.0);}
        out
    }
    fn residue(&self,r:u64)->u64 {unsafe{__gmpz_fdiv_ui(&self.0,r)}}
    fn small(&self)->u64 {unsafe{__gmpz_get_ui(&self.0)}}
    fn bytes(&self)->usize {self.0.alloc as usize*std::mem::size_of::<c_ulong>()}
}
impl Drop for Z {fn drop(&mut self){unsafe{__gmpz_clear(&mut self.0);}}}
fn gcd(mut a:u64,mut b:u64)->u64 {while b!=0 {(a,b)=(b,a%b);} a}

struct Tree {
    product:Z,
    bytes:usize,
    children:Option<(Box<Tree>,Box<Tree>)>,
}
impl Tree {
    fn word(x:u64)->Self {
        let product=Z::word(x);
        Self{bytes:product.bytes(),product,children:None}
    }
    fn join(a:Self,b:Self)->Self {
        let product=Z::product(&a.product,&b.product);
        Self{bytes:product.bytes()+a.bytes+b.bytes,product,children:Some((Box::new(a),Box::new(b)))}
    }
    fn queries(data:&[(usize,u64)])->Self {
        if data.len()==1 {return Self::word(data[0].1);}
        let (a,b)=data.split_at(data.len()/2);
        Self::join(Self::queries(a),Self::queries(b))
    }
    fn descend(&self,r:u64)->u64 {
        if let Some((left,right))=&self.children {
            return match gcd(r,left.product.residue(r)) {
                1=>right.descend(r), x if x==r=>left.descend(r), p=>p
            };
        }
        self.product.small()
    }
    // Only one path of remainder temporaries is live at a time.
    fn remainders(&self,parent:&Z,live:usize,peak:&mut usize,out:&mut Vec<u64>) {
        let rem=Z::remainder(parent,&self.product);
        let live=live+rem.bytes(); *peak=(*peak).max(live);
        if let Some((a,b))=&self.children {
            a.remainders(&rem,live,peak,out);
            b.remainders(&rem,live,peak,out);
        } else {
            out.push(gcd(self.product.small(),rem.small()));
        }
    }
}

#[derive(Default)]
struct Anchors { roots:Vec<Option<Tree>>, labels:HashSet<u64> }
impl Anchors {
    fn add(&mut self,p:u64) {
        if !self.labels.insert(p) {return;}
        let mut tree=Tree::word(p);
        for slot in &mut self.roots {
            match slot.take() {
                None=>{*slot=Some(tree);return;}
                Some(old)=>tree=Tree::join(old,tree)
            }
        }
        self.roots.push(Some(tree));
    }
    fn product(&self)->Z {
        self.roots.iter().flatten().fold(Z::word(1),|a,b|Z::product(&a,&b.product))
    }
    fn bytes(&self)->usize {self.roots.iter().flatten().map(|p|p.bytes).sum()}
    fn saturated_factor(&self,r:u64)->u64 {
        for root in self.roots.iter().flatten() {
            match gcd(r,root.product.residue(r)) {
                1=>continue, x if x==r=>return root.descend(r), p=>return p
            }
        }
        panic!("saturated gcd without a supporting anchor")
    }
}

#[derive(Default)]
struct Stats {
    rows:usize,blocks:usize,queries:usize,empty_dictionary:usize,
    gcd_one:usize,proper:usize,saturated:usize,invalid_partner:usize,
    squares:usize,peak_tree_bytes:usize,max_queries:usize,max_delay:usize,delay_rows:usize,
}
struct Stream {
    name:String,p:u64,l:u64,r:u64,anchors:Anchors,stats:Stats,
    rows:Vec<(usize,Option<u64>)>,
}
impl Stream {
    fn new(name:&str,p:u64,l:u64,r:u64)->Self {
        assert!(1<p && p<l && (l as u128)<(p as u128).pow(2));
        assert!((r as u128)<(p as u128).pow(3));
        Self{name:name.into(),p,l,r,anchors:Anchors::default(),stats:Stats::default(),rows:Vec::new()}
    }
    fn offer(&mut self,seq:usize,rest:&str) {
        assert_eq!(seq,self.stats.rows+1);
        self.stats.rows+=1;
        // Values longer than a native word exceed the validated word bound.
        let hex=rest.trim_start_matches('0');
        self.rows.push((seq,if hex.len()>16 || hex.is_empty() {None}
                            else {Some(u64::from_str_radix(hex,16).unwrap())}));
    }
    fn release(&mut self) {
        if self.rows.is_empty() {return;}
        let last=self.rows.last().unwrap().0;
        let mut singles=Vec::new();
        let mut queries=Vec::new();
        let mut output=Vec::new();
        let square_lo=(self.p as u128).pow(2);
        for &(seq,entry) in &self.rows {
            let Some(r)=entry else {continue};
            if r==1 {output.push((seq,1,1));continue;}
            if self.p<r && r<=self.l {
                singles.push(r);output.push((seq,1,r));continue;
            }
            if r>self.r || (r as u128)<=square_lo {continue;}
            let a=r.isqrt();
            if a*a==r {
                if self.p<a && a<=self.l {output.push((seq,a,a));self.stats.squares+=1;}
                continue;
            }
            queries.push((seq,r));
        }
        self.stats.blocks+=1;self.stats.queries+=queries.len();
        self.stats.max_queries=self.stats.max_queries.max(queries.len());
        if !queries.is_empty() && !self.anchors.labels.is_empty() {
            let lookup=self.anchors.product();
            let tree=Tree::queries(&queries);
            let mut found=Vec::with_capacity(queries.len());
            let mut peak=0;
            tree.remainders(&lookup,0,&mut peak,&mut found);
            self.stats.peak_tree_bytes=self.stats.peak_tree_bytes.max(
                self.anchors.bytes()+lookup.bytes()+tree.bytes+peak);
            assert_eq!(found.len(),queries.len());
            for (&(seq,r),g) in queries.iter().zip(found) {
                if g==1 {self.stats.gcd_one+=1;continue;}
                let p=if g==r {
                    self.stats.saturated+=1;self.anchors.saturated_factor(r)
                } else {self.stats.proper+=1;g};
                assert!(1<p && p<r && r%p==0);
                let q=r/p;
                if p<=self.p||q<=self.p||p>self.l||q>self.l {
                    self.stats.invalid_partner+=1;continue;
                }
                output.push((seq,p.min(q),p.max(q)));
            }
        } else {self.stats.empty_dictionary+=queries.len();}
        output.sort_unstable();
        for (seq,a,b) in output {
            println!("{}\t{}\t{}\t{}\t{}",self.name,seq,last,a,b);
            if a>1 && a!=b {
                self.stats.max_delay=self.stats.max_delay.max(last-seq);
                self.stats.delay_rows+=last-seq;
            }
        }
        for p in singles {self.anchors.add(p);}
        self.stats.peak_tree_bytes=self.stats.peak_tree_bytes.max(self.anchors.bytes());
        self.rows.clear();
    }
    fn finish(mut self) {
        self.release();
        let s=self.stats;
        assert_eq!(s.queries,s.empty_dictionary+s.gcd_one+s.proper+s.saturated);
        eprintln!("{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
            self.name,s.rows,s.blocks,self.anchors.labels.len(),s.queries,s.empty_dictionary,s.gcd_one,s.proper,
            s.saturated,s.invalid_partner,s.squares,s.max_queries,s.max_delay,s.delay_rows,s.peak_tree_bytes);
    }
}

mod offline {use super::*;include!("theory_offline.rs");}

fn main() {
    let args:Vec<_>=std::env::args().collect();
    if args.get(1).is_some_and(|s| s=="--offline4") {
        let chunk:usize=args.get(2).map(|s|s.parse().unwrap()).unwrap_or(512);
        assert!(chunk>0);offline::run(chunk);return;
    }
    let block:usize=args.get(1).expect("block size").parse().unwrap();
    assert!(block>0);
    let mut current:Option<Stream>=None;
    println!("n_hex\tseq\treleased_at\tlp1\tlp2");
    eprintln!("n_hex\trows\tblocks\tunique_anchors\tunresolved_queries\tempty_dictionary\tgcd_one\tproper\tsaturated\tinvalid_partner\tsquare_edges\tpeak_query_rows\tmax_double_delay\ttotal_double_delay\tpeak_explicit_gmp_limb_bytes");
    for line in io::stdin().lock().lines() {
        let line=line.unwrap();
        let mut t=line.split('\t');
        let n=t.next().unwrap();
        let seq=t.next().unwrap().parse().unwrap();
        let p=t.next().unwrap().parse().unwrap();
        let l=t.next().unwrap().parse().unwrap();
        let r=t.next().unwrap().parse().unwrap();
        let rest=t.next().unwrap();assert!(t.next().is_none());
        if current.as_ref().map(|s|s.name.as_str())!=Some(n) {
            if let Some(old)=current.take(){old.finish();}
            current=Some(Stream::new(n,p,l,r));
        }
        let s=current.as_mut().unwrap();
        assert_eq!((s.p,s.l,s.r),(p,l,r));
        s.offer(seq,rest);
        if s.rows.len()==block {s.release();}
    }
    if let Some(old)=current {old.finish();}
}
