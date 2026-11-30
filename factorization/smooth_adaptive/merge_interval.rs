impl Interval {
    pub fn combine(self, other: Self) -> Option<Self> {
        if self.lower == 0 || other.lower == 0 {
            return None;
        }
        let low = u128::from(self.lower) * u128::from(other.lower);
        let high = u128::from(self.upper) * u128::from(other.upper);
        let discard = (128 - high.leading_zeros()).saturating_sub(63);
        let shift = self
            .shift
            .checked_add(other.shift)?
            .checked_add(discard as usize)?;
        Some(Self {
            lower: (low >> discard) as u64,
            upper: (((high - 1) >> discard) + 1) as u64,
            shift,
        })
    }
}
