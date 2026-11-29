"""Weighted large-prime graph for an independent online nullity/productivity check.

An edge carries signed factor-base parity and one CRT sign bit. Path XOR
potentials on a spanning forest project each closing edge to a fundamental
cycle. Gaussian elimination on those cycle labels decides square dependence.
"""


class CycleGraph:
    def __init__(self):
        self.parent = {}
        self.size = {}
        self.label = {}
        self.columns = {}
        self.basis = {}
        self.cycles = 0
        self.nullity = 0
        self.productive = False

    def find(self, vertex):
        if vertex not in self.parent:
            self.parent[vertex] = vertex
            self.size[vertex] = 1
            self.label[vertex] = 0
        root = vertex
        total = 0
        while self.parent[root] != root:
            total ^= self.label[root]
            root = self.parent[root]
        self.parent[vertex] = root
        self.label[vertex] = total
        return root, total

    def add(self, base, large, char):
        ends = [p for p, e in large for _ in range(e)]
        if len(ends) > 2:
            raise ValueError("edge has more than two nonbase prime factors")
        ends.extend([1] * (2-len(ends)))
        left, a = self.find(ends[0])
        right, b = self.find(ends[1])
        mask = a ^ b ^ char
        for p, e in base:
            if e & 1:
                mask ^= 1 << self.columns.setdefault(p, len(self.columns)+1)
        if left != right:
            if self.size[left] < self.size[right]:
                left, right = right, left
            self.parent[right] = left
            self.size[left] += self.size[right]
            self.label[right] = mask
            return
        self.cycles += 1
        while mask > 1:
            top = mask.bit_length()-1
            if top not in self.basis:
                self.basis[top] = mask
                return
            mask ^= self.basis[top]
        self.nullity += 1
        self.productive |= bool(mask)
