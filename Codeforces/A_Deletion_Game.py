T = int(input())

for t in range(T):
    input()
    nums = list(map(int, input().split()))

    # if t not in {2}:
    #     continue
    # print(f"BEGIN {nums=}")

    # erased = set()  # {i}
    targets = {}  # num -> [(i, i)]
    for i, num in enumerate(nums):
        for j in range(i + 1):
            sum = num + nums[j]
            targets.setdefault(sum, []).append((j, i))
    # print(targets.keys())
    # print(len(erased))
    print(len([num for num in nums if num in targets]))
