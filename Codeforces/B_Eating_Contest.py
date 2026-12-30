T = int(input())

for t in range(T):
    rows, cols = list(map(int, input().split()))
    x, y = list(map(int, input().split()))

    if x in {1, rows} or y in {1, cols}:
        print("Alice")
        continue

    if (rows * cols - 5) % 2 == 1:
        print("Alice")
    else:
        print("Bob")
