/// The negative half stores x = -i-1. Active roots satisfy 0 <= r < p.
#[inline(always)]
fn negative_index(prime: usize, root: i32) -> usize {
    debug_assert!(root >= 0 && (root as usize) < prime);
    prime - 1 - root as usize
}
