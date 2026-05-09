# -*- coding: utf-8 -*-
import sys
import io

# 设置标准输出为UTF-8编码
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def bubble_sort(arr):
    """
    冒泡排序算法
    时间复杂度: O(n²)
    空间复杂度: O(1)
    """
    n = len(arr)
    for i in range(n):
        # 优化：如果某一轮没有发生交换，说明已经有序
        swapped = False
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                swapped = True
        if not swapped:
            break
    return arr


if __name__ == "__main__":
    # 测试示例
    test_arr = [64, 34, 25, 12, 22, 11, 90]
    print(f"排序前: {test_arr}")
    sorted_arr = bubble_sort(test_arr)
    print(f"排序后: {sorted_arr}")
