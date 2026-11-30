// Four synchronous waves from the final singleton set of one recorded stream.
struct Replay {
    n:String,p:u64,l:u64,r:u64,rows:usize,
    seen:HashSet<u64>,pending:Vec<(usize,u64)>,
}
impl Replay {
    fn new(n:&str,p:u64,l:u64,r:u64)->Self {
        assert!(1<p && p<l && (l as u128)<(p as u128).pow(2) && (r as u128)<(p as u128).pow(3));
        Self{n:n.to_owned(),p,l,r,rows:0,seen:HashSet::new(),pending:Vec::new()}
    }
    fn output(&self,seq:usize,a:u64,b:u64,w:usize) {
        println!("{}\t{}\t{}\t{}\t{}",self.n,seq,a.min(b),a.max(b),w);
    }
    fn offer(&mut self,seq:usize,raw:&str) {
        assert_eq!(seq,self.rows+1);self.rows=seq;
        let hex=raw.trim_start_matches('0');
        if hex.is_empty()||hex.len()>16 {return;}
        let r=u64::from_str_radix(hex,16).unwrap();
        if r==1 {self.output(seq,1,1,0);return;}
        if self.p<r && r<=self.l {
            self.output(seq,1,r,0);self.seen.insert(r);return;
        }
        if r>self.r || (r as u128)<=(self.p as u128).pow(2) {return;}
        let a=r.isqrt();
        if a*a==r {
            if self.p<a && a<=self.l {self.output(seq,a,a,0);}
            return;
        }
        self.pending.push((seq,r));
    }
    fn run(mut self,chunk:usize) {
        let mut fresh:Vec<_>=self.seen.iter().copied().collect();
        for wave in 1..=4 {
            // Deterministic construction; sources discovered in this wave
            // cannot enter the dictionary until every current input is read.
            fresh.sort_unstable();
            let mut delta=Anchors::default();
            for p in fresh.drain(..) {delta.add(p);}
            let dictionary=delta.product();
            let queries=self.pending.len();
            let mut remaining=Vec::new();
            let mut proper=0;let mut saturated=0;let mut invalid=0;
            let mut no_overlap=0;let mut untested=0;
            let mut peak=delta.bytes()+dictionary.bytes();
            if delta.labels.is_empty() {
                untested=queries;
                remaining=std::mem::take(&mut self.pending);
            } else {
                for slice in self.pending.chunks(chunk) {
                    let qt=Tree::queries(slice);
                    let mut gcds=Vec::with_capacity(slice.len());
                    let mut depth=0;
                    qt.remainders(&dictionary,0,&mut depth,&mut gcds);
                    peak=peak.max(delta.bytes()+dictionary.bytes()+qt.bytes+depth);
                    for (&(seq,r),g) in slice.iter().zip(gcds) {
                        if g==1 {no_overlap+=1;remaining.push((seq,r));continue;}
                        let a=if g==r {saturated+=1;delta.saturated_factor(r)}
                              else {proper+=1;g};
                        assert!(1<a && a<r && r%a==0);
                        let b=r/a;
                        if a<=self.p || b<=self.p || a>self.l || b>self.l {invalid+=1;continue;}
                        self.output(seq,a,b,wave);
                        for q in [a,b] {if self.seen.insert(q){fresh.push(q);}}
                    }
                }
            }
            assert_eq!(queries,no_overlap+untested+proper+saturated);
            eprintln!("{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",self.n,wave,self.rows,
                queries,delta.labels.len(),no_overlap,untested,proper,saturated,invalid,fresh.len(),remaining.len(),peak);
            self.pending=remaining;
        }
    }
}

pub(super) fn run(chunk:usize) {
    let mut current:Option<Replay>=None;
    println!("n_hex\tseq\tlp1\tlp2\twave");
    eprintln!("n_hex\twave\tstream_rows\tincoming_queries\tfresh_labels\tgcd_one\tuntested_empty_delta\tproper\tsaturated\tinvalid_partner\tnext_labels\tremaining_queries\taccounted_limb_bytes");
    for line in io::stdin().lock().lines(){
        let line=line.unwrap();
        let mut t=line.split('\t');
        let n=t.next().unwrap();let seq=t.next().unwrap().parse().unwrap();
        let p=t.next().unwrap().parse().unwrap();let l=t.next().unwrap().parse().unwrap();
        let r=t.next().unwrap().parse().unwrap();let raw=t.next().unwrap();assert!(t.next().is_none());
        if current.as_ref().map(|s|s.n.as_str())!=Some(n) {
            if let Some(old)=current.take() {old.run(chunk);}
            current=Some(Replay::new(n,p,l,r));
        }
        let s=current.as_mut().unwrap();assert_eq!((s.p,s.l,s.r),(p,l,r));s.offer(seq,raw);
    }
    if let Some(old)=current {old.run(chunk);}
}
