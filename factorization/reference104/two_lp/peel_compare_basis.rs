//! Materialize a canonical binary exterior-cycle basis, in original row coordinates.
use std::collections::HashMap;
use std::ptr;
use std::slice;

struct Graph {
    labels: HashMap<u64, usize>,
    representative: Vec<usize>,
    size: Vec<usize>,
    forest: Vec<Vec<(usize,u32)>>,
}

impl Graph {
    fn new() -> Self {
        Self { labels: HashMap::new(), representative: Vec::new(), size: Vec::new(), forest: Vec::new() }
    }
    fn vertex(&mut self, label:u64) -> usize {
        if let Some(&v)=self.labels.get(&label) { return v; }
        let v=self.forest.len();
        self.labels.insert(label,v);
        self.representative.push(v);
        self.size.push(1);
        self.forest.push(Vec::new());
        v
    }
    fn root(&mut self, mut v:usize) -> usize {
        while self.representative[v]!=v {
            self.representative[v]=self.representative[self.representative[v]];
            v=self.representative[v];
        }
        v
    }
    fn add_tree_edge(&mut self, a:usize,b:usize,row:u32) -> bool {
        let (mut u,mut v)=(self.root(a),self.root(b));
        if u==v {return false;}
        if self.size[u]<self.size[v] {std::mem::swap(&mut u,&mut v);}
        self.representative[v]=u;
        self.size[u]+=self.size[v];
        self.forest[a].push((b,row));
        self.forest[b].push((a,row));
        true
    }
}

/// Returns a length-prefixed list of sorted supports; row IDs are one-based.
fn cycles(a:&[u64],b:&[u64],kind:&[u8])->(Vec<u32>,usize,usize) {
    let mut graph=Graph::new();
    let mut closing=Vec::new();
    let mut accepted=0;
    for i in 0..a.len() {
        if kind[i]==0 {continue;}
        accepted+=1;
        let left=graph.vertex(a[i]);
        let right=graph.vertex(b[i]);
        let row=i as u32+1;
        if !graph.add_tree_edge(left,right,row) {closing.push((left,right,row));}
    }
    let vertices=graph.forest.len();
    let mut parent=vec![usize::MAX;vertices];
    let mut parent_edge=vec![0;vertices];
    let mut depth=vec![0_u32;vertices];
    let mut stack=Vec::new();
    for start in 0..vertices {
        if parent[start]!=usize::MAX {continue;}
        parent[start]=start;
        stack.push(start);
        while let Some(v)=stack.pop() {
            for &(child,row) in &graph.forest[v] {
                if parent[child]!=usize::MAX {continue;}
                parent[child]=v;
                parent_edge[child]=row;
                depth[child]=depth[v]+1;
                stack.push(child);
            }
        }
    }
    let count=closing.len();
    let mut output=Vec::new();
    let mut support=Vec::new();
    for (mut x,mut y,row) in closing {
        support.clear();
        support.push(row);
        while x!=y {
            if depth[x]>=depth[y] {
                support.push(parent_edge[x]);
                x=parent[x];
            } else {
                support.push(parent_edge[y]);
                y=parent[y];
            }
        }
        support.sort_unstable();
        output.push(support.len() as u32);
        output.extend_from_slice(&support);
    }
    (output,count,accepted)
}

#[no_mangle]
pub unsafe extern "C" fn peel_basis(a:*const u64,b:*const u64,kind:*const u8,n:usize,
                                    data:*mut *mut u32,len:*mut usize,count:*mut usize,accepted:*mut usize)->i32 {
    if n>=u32::MAX as usize || a.is_null() || b.is_null() || kind.is_null()
        || data.is_null() || len.is_null() || count.is_null() || accepted.is_null() {return 0;}
    let (result,cycles,rows)=cycles(unsafe {slice::from_raw_parts(a,n)},unsafe {slice::from_raw_parts(b,n)},
                                   unsafe {slice::from_raw_parts(kind,n)});
    let mut result=result.into_boxed_slice();
    unsafe {
        *len=result.len(); *count=cycles; *accepted=rows;
        *data=result.as_mut_ptr();
    }
    std::mem::forget(result);
    1
}
#[no_mangle]
pub unsafe extern "C" fn peel_basis_free(data:*mut u32, len:usize) {
    if !data.is_null() {
        unsafe {drop(Box::from_raw(ptr::slice_from_raw_parts_mut(data,len)));}
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn smooth_loops_parallel_and_triangle() {
        let (out,dim,rows)=cycles(&[1,1,2,1,7,8,0],&[1,2,3,3,8,7,0],&[1,1,1,1,1,1,0]);
        assert_eq!((dim,rows),(3,6));
        assert_eq!(out,[1,1,3,2,3,4,2,5,6]);
    }
}
