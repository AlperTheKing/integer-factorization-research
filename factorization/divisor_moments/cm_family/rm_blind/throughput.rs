pub fn worker() {
    use std::io::{self, BufRead, Write};
    let input = io::stdin().lock();
    let mut output = io::stdout().lock();
    for line in input.lines() {
        let line = line.unwrap();
        let mut fields = line.split_whitespace();
        let arm: usize = fields.next().unwrap().parse().unwrap();
        let mut count = 0;
        for x in fields {
            let n = x.parse().unwrap();
            verify(n, black_box(solve(black_box(n), arm)).0);
            count += 1;
        }
        writeln!(output, "{count}").unwrap();
        output.flush().unwrap();
    }
}
pub fn throughput(path: &str) {
    use std::io::{BufRead, BufReader, Write};
    use std::process::{Command, Stdio};
    let path = fs::read_to_string(path).unwrap();
    let panel: Vec<u64> = path
        .lines()
        .skip(1)
        .map(|l| l.split_once('\t').unwrap().1.parse().unwrap())
        .collect();
    assert_eq!(panel.len(), 30);
    let mut procs = (0..2)
        .map(|_| {
            let mut child = Command::new(std::env::current_exe().unwrap())
                .arg("worker")
                .stdin(Stdio::piped())
                .stdout(Stdio::piped())
                .spawn()
                .unwrap();
            let i = child.stdin.take().unwrap();
            let o = BufReader::new(child.stdout.take().unwrap());
            (child, i, o)
        })
        .collect::<Vec<_>>();
    for (_, w, r) in &mut procs {
        for arm in [0, 2] {
            writeln!(w, "{arm} 1022117").unwrap();
            w.flush().unwrap();
            let mut ack = String::new();
            r.read_line(&mut ack).unwrap();
            assert_eq!(ack.trim(), "1");
        }
    }
    println!("pass\tarm\tworkers\tinputs\twall_ns");
    for pass in 0..3 {
        for slot in 0..4 {
            let group = (slot + pass) % 4;
            let arm = if group / 2 == 0 { 0 } else { 2 };
            let count = group % 2 + 1;
            let mut requests = vec![format!("{arm}"); count];
            for k in 0..30 {
                let n = panel[(7 * k + 11 * pass) % 30];
                requests[k % count].push_str(&format!(" {n}"));
            }
            let start = Instant::now();
            for (i, (_, w, _)) in procs.iter_mut().take(count).enumerate() {
                writeln!(w, "{}", requests[i]).unwrap();
                w.flush().unwrap();
            }
            for (_, _, r) in procs.iter_mut().take(count) {
                let mut ack = String::new();
                r.read_line(&mut ack).unwrap();
                assert_eq!(ack.trim().parse::<usize>().unwrap(), 30 / count);
            }
            println!(
                "{pass}\t{}\t{count}\t30\t{}",
                METHODS[arm],
                start.elapsed().as_nanos()
            );
        }
    }
    for (mut c, i, _) in procs {
        drop(i);
        assert!(c.wait().unwrap().success());
    }
}
