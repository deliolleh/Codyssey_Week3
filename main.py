"""Mini NPU Simulator - MAC 연산 기반 패턴 판별기."""


def mac(pattern, filter_matrix):
    """두 n x n 행렬을 위치별로 곱해서 모두 더한 값(MAC 점수)을 반환한다.

    Multiply-Accumulate: 같은 위치의 값끼리 곱하고(Multiply),
    그 결과를 하나의 변수에 계속 누적해서 더한다(Accumulate).
    외부 라이브러리 없이 반복문으로만 구현한다.
    """
    score = 0.0
    for row in range(len(pattern)):
        for col in range(len(pattern[row])):
            score += pattern[row][col] * filter_matrix[row][col]

    return score


def get_size(matrix):
    """행렬이 정사각형이면 한 변의 길이를, 아니면 None을 반환한다."""
    if not matrix:
        return None

    size = len(matrix)
    for row in matrix:
        if len(row) != size:
            return None

    return size


def is_same_size(matrix_a, matrix_b):
    """두 행렬이 같은 크기의 정사각 행렬인지 확인한다."""
    size_a = get_size(matrix_a)
    size_b = get_size(matrix_b)

    return size_a is not None and size_a == size_b


if __name__ == '__main__':
    cross_filter = [
        [0, 1, 0],
        [1, 1, 1],
        [0, 1, 0],
    ]
    x_filter = [
        [1, 0, 1],
        [0, 1, 0],
        [1, 0, 1],
    ]

    print('십자가 입력 x 십자가 필터 :', mac(cross_filter, cross_filter))
    print('십자가 입력 x X 필터      :', mac(cross_filter, x_filter))
    print('X 입력 x X 필터           :', mac(x_filter, x_filter))
    print('X 입력 x 십자가 필터      :', mac(x_filter, cross_filter))
