"""Give the frozen PARI proof procedure a larger fixed stack on a clean retry."""
import cover_holdout_population as population


class LargerStackPari(population.Pari):
    def __init__(self, library):
        super().__init__(library)
        self.lib.pari_close()
        self.lib.pari_init(256 << 20, 65536)


if __name__ == "__main__":
    population.Pari = LargerStackPari
    population.main("label")
