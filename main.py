"""Mini NPU Simulator - MAC 연산 기반 패턴 판별기."""

# 프로그램 내부에서 사용하는 표준 라벨
CROSS = 'Cross'
X = 'X'
UNDECIDED = 'UNDECIDED'

# 원본 데이터의 여러 표기를 표준 라벨로 바꾸기 위한 대응표
# expected 값은 '+' / 'x', filters 키는 'cross' / 'x' 로 들어온다.
LABEL_TABLE = {
    '+': CROSS,
    'cross': CROSS,
    'x': X,
}

# 두 점수의 차이가 이 값보다 작으면 동점(UNDECIDED)으로 본다.
EPSILON = 1e-9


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


def normalize_label(raw_label):
    """'+', 'cross', 'x' 등의 표기를 표준 라벨(Cross / X)로 통일한다.

    데이터마다 라벨 표기가 다르면 비교할 때마다 조건문이 늘어나고
    실수하기 쉬우므로, 읽어 들이는 즉시 한 가지 표기로 통일한다.
    대응표에 없는 값이면 None을 반환해 호출한 쪽에서 오류로 처리한다.
    """
    if not isinstance(raw_label, str):
        return None

    return LABEL_TABLE.get(raw_label.strip().lower())


def judge(score_a, score_b, label_a, label_b):
    """두 점수를 비교해 승자의 라벨을 반환한다.

    실수 연산은 오차가 쌓여 수학적으로 같은 값도 미세하게 어긋난다.
    따라서 == 로 비교하지 않고, 차이가 EPSILON 미만이면 동점으로 본다.
    """
    if abs(score_a - score_b) < EPSILON:
        return UNDECIDED

    if score_a > score_b:
        return label_a

    return label_b


def run_user_mode():
    """모드 1: 사용자에게 3x3 필터 2개와 패턴을 입력받아 판정한다."""
    print('아직 구현되지 않은 기능입니다. (3단계에서 작성)')


def run_json_mode():
    """모드 2: data.json의 필터와 패턴을 읽어 일괄 판정한다."""
    print('아직 구현되지 않은 기능입니다. (4단계에서 작성)')


def main():
    """모드를 선택받아 해당 기능을 실행한다."""
    print('=== Mini NPU Simulator ===')
    print()
    print('[모드 선택]')
    print('1. 사용자 입력 (3x3)')
    print('2. data.json 분석')

    while True:
        choice = input('선택: ').strip()

        if choice == '1':
            run_user_mode()
            return

        if choice == '2':
            run_json_mode()
            return

        print('1 또는 2 중에서 선택하세요.')


if __name__ == '__main__':
    main()
