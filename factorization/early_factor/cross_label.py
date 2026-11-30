"""Apply the fixed oracle with a 256 MiB PARI stack to the original 96 identities."""
import cross_inputs
from cover_holdout_label import LargerStackPari

if __name__ == "__main__":
    cross_inputs.Pari = LargerStackPari
    cross_inputs.main("label")
