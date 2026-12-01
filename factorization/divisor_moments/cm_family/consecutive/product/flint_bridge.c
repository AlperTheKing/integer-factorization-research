#include <flint/flint.h>
#include <flint/nmod_poly.h>

void cm_polynomial_start(void)
{
    flint_set_num_threads(1);
}

void cm_derivative_values(ulong *values, const ulong *labels, slong count, ulong n)
{
    nmod_poly_t product, derivative;
    nmod_poly_init(product, n);
    nmod_poly_init(derivative, n);
    nmod_poly_product_roots_nmod_vec(product, labels, count);
    nmod_poly_derivative(derivative, product);
    nmod_poly_evaluate_nmod_vec_fast(values, derivative, labels, count);
    nmod_poly_clear(derivative);
    nmod_poly_clear(product);
}
