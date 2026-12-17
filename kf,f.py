import sympy as sp

x = sp.symbols('x')
expr = 3*x**4 - 8*x**3 - 18*x**2 + 2

roots = sp.nroots(expr)
print(roots)