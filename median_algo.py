import random
from collections import Counter

def sort_and_split(nums, delimiter):
    sorted_nums = sorted(nums)
    left = [x for x in sorted_nums if x < delimiter]
    right = [x for x in sorted_nums if x > delimiter]
    return left, right

def nearest_median_to(nums, point):
    leaderboard = dict

num_list = [random.randint(1, 20) for _ in range(100)]
count = Counter(num_list)

median = count.most_common(1)[0][0]

left, right = sort_and_split(count.keys(), median)

print(f" list: {num_list} \n\n count: {count} \n\n median: {median} \n\n")
print(f" left: {left} \n\n right: {right}")

