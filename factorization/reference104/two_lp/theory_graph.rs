//! Exact LP-nullity audit on ordered, deduplicated edges. Educational product-tree checks.
use std::collections::{BTreeMap, HashMap, HashSet, VecDeque};
use std::io::{self, BufRead};

#[derive(Default)]
struct Forest {
    index: HashMap<u64, usize>,
    parent: Vec<usize>,
    size: Vec<usize>,
    cycles: usize,
}

impl Forest {
    fn vertex(&mut self, p: u64) -> usize {
        if let Some(&i) = self.index.get(&p) {return i;}
        let i = self.parent.len();
        self.index.insert(p,i);
        self.parent.push(i);
        self.size.push(1);
        i
    }
    fn root(&mut self, mut v: usize) -> usize {
        while self.parent[v] != v {
            self.parent[v] = self.parent[self.parent[v]];
            v = self.parent[v];
        }
        v
    }
    fn add(&mut self, (a,b): (u64,u64)) -> bool {
        let (i,j) = (self.vertex(a),self.vertex(b));
        let (mut i,mut j) = (self.root(i),self.root(j));
        if i == j {self.cycles+=1; return true;}
        if self.size[i]<self.size[j] {std::mem::swap(&mut i,&mut j);}
        self.parent[j]=i;
        self.size[i]+=self.size[j];
        false
    }
}

fn gcd(mut x: u64, mut y: u64) -> u64 {
    while y!=0 {(x,y)=(y,x%y);}
    x
}

// Builds the residues of a balanced product tree for a single query. A bulk
// implementation can use GMP products and a query remainder tree instead.
fn product_probe(r:u64, primes:&[u64]) -> (u64,Option<u64>) {
    assert!(r>1);
    let size=primes.len().next_power_of_two();
    let mut tree=vec![1u64;size*2];
    for (i,&p) in primes.iter().enumerate() {tree[size+i]=p%r;}
    for i in (1..size).rev() {
        tree[i]=((tree[2*i] as u128*tree[2*i+1] as u128)%r as u128) as u64;
    }
    let d=gcd(r,tree[1]);
    if d==1 {return (d,None);}
    let mut i=1;
    while i<size {
        i=if gcd(r,tree[2*i])>1 {2*i} else {2*i+1};
    }
    (d,Some(primes[i-size]))
}

const MODES:[&str;8]=["one","square","both_seen","one_seen","propagate","final_anchor",
                        "anchored_components","all"];

fn audit(edges:&[(u64,u64)]) -> BTreeMap<&'static str,usize> {
    let mut info=BTreeMap::new();
    let mut graphs:Vec<Forest>=(0..MODES.len()).map(|_|Forest::default()).collect();
    let anchors:HashSet<_>=edges.iter().filter(|&&(a,b)|a==1&&b>1).map(|&(_,b)|b).collect();
    let mut linked=Forest::default();
    for &edge in edges {linked.add(edge);}
    let one=linked.vertex(1);
    let hub=linked.root(one);
    let mut neighbors:HashMap<u64,Vec<u64>>=HashMap::new();
    for &(a,b) in edges {
        if a>1 && a!=b {
            neighbors.entry(a).or_default().push(b);
            neighbors.entry(b).or_default().push(a);
        }
    }
    let mut distance:HashMap<u64,usize>=anchors.iter().map(|&p|(p,0)).collect();
    let mut queue:VecDeque<u64>=anchors.iter().copied().collect();
    while let Some(p)=queue.pop_front() {
        let d=distance[&p];
        if let Some(ns)=neighbors.get(&p) {
            for &q in ns {
                if let std::collections::hash_map::Entry::Vacant(v)=distance.entry(q) {
                    v.insert(d+1); queue.push_back(q);
                }
            }
        }
    }
    let mut waves:Vec<Forest>=(0..4).map(|_|Forest::default()).collect();
    let mut split_at=[0usize;4];
    let mut known=HashSet::new();
    let mut expanded=HashSet::new();
    let mut fringe:HashMap<u64,usize>=HashMap::new();
    let mut outer:HashMap<(u64,u64),usize>=HashMap::new();
    for &edge @ (a,b) in edges {
        assert!(0<a && a<=b);
        let single=a==1;
        let square=!single && a==b;
        let prior=u32::from(known.contains(&a))+u32::from(known.contains(&b));
        let discovered=expanded.contains(&a)||expanded.contains(&b);
        let final_count=u32::from(anchors.contains(&a))+u32::from(anchors.contains(&b));
        let idx=linked.index[&a];
        let touches=linked.root(idx)==hub;
        let da=distance.get(&a).copied().unwrap_or(usize::MAX);
        let db=distance.get(&b).copied().unwrap_or(usize::MAX);
        let layer=da.min(db);
        for (j,graph) in waves.iter_mut().enumerate() {
            if single||square||j>=layer {graph.add(edge);}
            if !single && !square && j>=layer {split_at[j]+=1;}
        }
        let active=[single,single||square,single||square||prior==2,single||square||prior>0,
                    single||square||discovered,single||square||final_count>0,single||square||touches,true];
        for (i,yes) in active.into_iter().enumerate() {
            if yes {graphs[i].add(edge);}
        }
        if single {
            if b>1 {known.insert(b); expanded.insert(b); *info.entry("singles").or_default()+=1;}
            else {*info.entry("smooth").or_default()+=1;}
        } else if square {
            *info.entry("square_edges").or_default()+=1;
            // Square detection exposes its square root directly for later queries.
            expanded.insert(a);
        } else {
            if discovered {expanded.insert(a); expanded.insert(b);}
            *info.entry("distinct_edges").or_default()+=1;
            *info.entry(["prior0","prior1","prior2"][prior as usize]).or_default()+=1;
            if final_count==2 {*info.entry("internal").or_default()+=1;}
            if final_count==1 {*fringe.entry(if anchors.contains(&a){b}else{a}).or_default()+=1;}
            if final_count==0 {*outer.entry(edge).or_default()+=1;}
        }
    }
    for (name,g) in MODES.iter().zip(graphs.iter()) {info.insert(name,g.cycles);}
    for (i,k) in ["wave1","wave2","wave3","wave4"].iter().enumerate() {info.insert(k,waves[i].cycles);}
    for (i,k) in ["wave1_edges","wave2_edges","wave3_edges","wave4_edges"].iter().enumerate() {
        info.insert(k,split_at[i]);
    }
    let fringe_cycles=fringe.values().map(|v|v-1).sum::<usize>();
    let opaque_cycles=outer.values().map(|v|v-1).sum::<usize>();
    info.insert("fringe_cycles",fringe_cycles);
    info.insert("outer_opaque",opaque_cycles);
    info.insert("anchor_opaque",info["final_anchor"]+opaque_cycles);
    info.insert("anchors",anchors.len());
    for k in ["square_edges","distinct_edges","smooth","singles","internal","prior0","prior1","prior2"] {
        info.entry(k).or_default();
    }
    assert_eq!(info["one"],info["smooth"]+info["singles"]-info["anchors"]);
    assert_eq!(info["final_anchor"]-info["one"],info["square_edges"]+info["internal"]+fringe_cycles);
    assert_eq!(info["final_anchor"],info["wave1"]);
    assert!(info["one_seen"]<=info["final_anchor"] && info["anchor_opaque"]<=info["all"]);
    assert!(info["propagate"]<=info["all"]);
    info
}

fn fixtures() {
    let n=77u64;
    let anchors=[23,37];
    let r=23*37;
    assert_eq!(product_probe(r,&[]),(1,None));
    assert_eq!(product_probe(r,&anchors[..1]),(23,Some(23)));
    assert_eq!(product_probe(r,&anchors),(r,Some(23)));
    assert_eq!(product_probe(23*23,&anchors),(23,Some(23)));
    let ys=[10,24,2];
    for (&y,&z) in ys.iter().zip(&[23,37,r]) {assert_eq!(y*y%n,z%n);}
    let x=ys.iter().product::<u64>()%n;
    assert_eq!((gcd(x.abs_diff(r%n),n),gcd(x+r%n,n)),(7,11));
    for (rows,expected) in [([(1,23),(1,37),(23,37)],1), ([(1,23),(23,37),(1,37)],1),
                            ([(23,37),(1,23),(1,37)],0)] {
        let a=audit(&rows);
        assert_eq!((a["one_seen"],a["final_anchor"],a["all"]),(expected,1,1));
    }
    let outside=audit(&[(23,37),(23,37),(23,41),(37,41)]);
    assert_eq!((outside["one_seen"],outside["anchor_opaque"],outside["all"]),(0,1,2));
    let fringe=audit(&[(1,23),(1,37),(23,41),(37,41),(43,43)]);
    assert_eq!((fringe["internal"],fringe["fringe_cycles"],fringe["final_anchor"]),(0,1,2));
    // Cross-check the modular-product oracle on many two-endpoint cases,
    // including saturation and identical endpoints in a squarefree dictionary.
    let primes=[11,13,17,19,23,29,31,37];
    for subset in 0..256 {
        let known:Vec<_>=primes.iter().enumerate().filter(|(i,_)|(subset>>i)&1==1).map(|(_,p)|*p).collect();
        for (i,&a) in primes.iter().enumerate() {
            for &b in &primes[i..] {
                let (d,w)=product_probe(a*b,&known);
                let ans=primes.iter().filter(|&&p|(p==a||p==b)&&known.contains(&p)).product();
                assert_eq!(d,ans);
                assert_eq!(w.is_some(),d>1);
                if let Some(p)=w {assert!(known.contains(&p)&&(p==a||p==b));}
            }
        }
    }
    println!("9216 product-gcd checks; graph rank and genuine gcd witnesses passed");
}

fn main() {
    if std::env::args().nth(1).as_deref()==Some("--check") {fixtures();return;}
    let mut streams:BTreeMap<String,Vec<(u64,u64)>>=BTreeMap::new();
    for line in io::stdin().lock().lines() {
        let line=line.unwrap();
        let mut cols=line.split('\t');
        let stream=cols.next().unwrap();
        let a=cols.next().unwrap().parse().unwrap();
        let b=cols.next().unwrap().parse().unwrap();
        assert!(cols.next().is_none());
        streams.entry(stream.to_owned()).or_default().push((a,b));
    }
    let mut head=false;
    for (name,edges) in streams {
        let metrics=audit(&edges);
        if !head {println!("stream\t{}",metrics.keys().copied().collect::<Vec<_>>().join("\t"));head=true;}
        println!("{}\t{}",name,metrics.values().map(|v|v.to_string()).collect::<Vec<_>>().join("\t"));
    }
}
