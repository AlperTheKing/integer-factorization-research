//! Verify the quadratic Gauss-sum character for every exponent at small prime orders.
//! Compile with rustc --edition=2021 theta.rs -O -o /tmp/quadratic-theta.
const FIELD_LIMIT: u64 = 251;

fn prime(n: u64) -> bool {
    n >= 2 && (2..).take_while(|d| d * d <= n).all(|d| n % d != 0)
}

fn pow_mod(mut base: u64, mut exponent: u64, modulus: u64) -> u64 {
    let mut result = 1;
    while exponent != 0 {
        if exponent & 1 == 1 {
            result = result * base % modulus;
        }
        base = base * base % modulus;
        exponent >>= 1;
    }
    result
}

fn direct_theta(y: u64, order: u64, field: u64) -> u64 {
    (0..order).fold(0, |sum, t| (sum + pow_mod(y, t * t, field)) % field)
}

fn theta(y: u64, order: u64, field: u64) -> u64 {
    // At t, term = y^(t^2) and step = y^(2t+1). No division or root is required.
    let mut term = 1;
    let mut step = y;
    let square = y * y % field;
    let mut sum = 0;
    for _ in 0..order {
        sum = (sum + term) % field;
        term = term * step % field;
        step = step * square % field;
    }
    sum
}

fn squares(order: u64) -> Vec<bool> {
    let mut values = vec![false; order as usize];
    for t in 1..order {
        values[(t * t % order) as usize] = true;
    }
    values
}

#[derive(Default)]
struct Counts {
    order_field_pairs: usize,
    primitive_roots: usize,
    zero: usize,
    positive: usize,
    negative: usize,
}

fn verify(order: u64, field: u64, counts: &mut Counts) {
    assert!(prime(order) && order % 2 == 1 && (field - 1) % order == 0);
    let residue = squares(order);
    let mut roots = 0;
    for omega in 2..field {
        if pow_mod(omega, order, field) != 1 {
            continue;
        }
        // A nonidentity root has order exactly 'order' since that order is prime.
        roots += 1;
        let gauss = direct_theta(omega, order, field);
        let opposite = (field - gauss) % field;
        let norm = if residue[(order - 1) as usize] {
            order
        } else {
            field - order
        };
        assert_eq!(gauss * gauss % field, norm);
        assert!(gauss != opposite && order != gauss && order != opposite);
        for k in 0..order {
            let y = pow_mod(omega, k, field);
            let actual = theta(y, order, field);
            assert_eq!(actual, direct_theta(y, order, field));
            let expected = if k == 0 {
                counts.zero += 1;
                order % field
            } else if residue[k as usize] {
                counts.positive += 1;
                gauss
            } else {
                counts.negative += 1;
                opposite
            };
            assert_eq!(actual, expected, "ell={order}, r={field}, omega={omega}, k={k}");
        }
    }
    assert_eq!(roots, order as usize - 1);
    counts.order_field_pairs += 1;
    counts.primitive_roots += roots;
}

fn main() {
    let mut counts = Counts::default();
    let mut fields = 0;
    for field in (3..=FIELD_LIMIT).filter(|r| prime(*r)) {
        let before = counts.order_field_pairs;
        for order in (3..field).step_by(2) {
            if (field - 1) % order == 0 && prime(order) {
                verify(order, field, &mut counts);
            }
        }
        if counts.order_field_pairs > before {
            fields += 1;
        }
    }

    // The ambient field admits order 3, but 3 has order 6 in F_7.
    let true_order = (1..7).find(|&d| pow_mod(3, d, 7) == 1).unwrap();
    let reference = direct_theta(3, 3, 7);
    let actual = direct_theta(pow_mod(3, 2, 7), 3, 7);
    let predicted_negative = (7 - reference) % 7;
    assert_eq!((true_order, reference, actual, predicted_negative), (6, 1, 5, 6));
    println!("{{");
    println!("  \"field_limit\": {FIELD_LIMIT},");
    println!("  \"fields_with_an_odd_prime_order\": {fields},");
    println!("  \"order_field_pairs\": {},", counts.order_field_pairs);
    println!("  \"primitive_roots\": {},", counts.primitive_roots);
    println!("  \"zero_exponents\": {},", counts.zero);
    println!("  \"nonzero_square_exponents\": {},", counts.positive);
    println!("  \"nonsquare_exponents\": {},", counts.negative);
    println!("  \"all_exponent_checks\": {},", counts.zero + counts.positive + counts.negative);
    println!("  \"wrong_order_example\": {{\"field\":7,\"claimed\":3,\"element\":3,\"order\":6,\"k\":2,\"theta_element\":1,\"theta_power\":5,\"predicted\":6}}");
    println!("}}");
}
