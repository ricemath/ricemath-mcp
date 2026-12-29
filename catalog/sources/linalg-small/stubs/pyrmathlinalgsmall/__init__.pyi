# LinalgError: not defined in this module
# LinalgOverflowError: not defined in this module
def adjugate(a: Sequence[int], n: int) -> list[int]:
    'Return the row-major adjugate of dimensionless n by n integer matrix a.'
    ...
def characteristic_polynomial(a: Sequence[int], n: int) -> list[int]:
    'Return det(x*I-a) coefficients, highest power first, with no physical units.'
    ...
def determinant(a: Sequence[int], n: int) -> int:
    'Return det(a) for an n by n matrix; all entries are dimensionless.'
    ...
def rank(a: Sequence[int], rows: int, columns: int) -> int:
    'Return rational rank of row-major a; dimensions count dimensionless entries.'
    ...
def rref(a: Sequence[int], rows: int, columns: int) -> list[Fraction]:
    'Return the row-major reduced row echelon form, with no physical units.'
    ...
def solve(a: Sequence[int], n: int, b: Sequence[int]) -> list[Fraction]:
    'Return the exact solution of a*x=b; entries have no physical units.'
    ...
