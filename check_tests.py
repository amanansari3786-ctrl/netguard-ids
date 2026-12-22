import tests.test_adapters as m
for n in dir(m):
    if n.startswith('Test'):
        print(n)
