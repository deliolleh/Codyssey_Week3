"""Mini NPU Simulator - MAC 연산 기반 패턴 판별기.

함수는 main()부터 시작해 호출되는 순서대로 아래로 내려가도록 배치했다.
파이썬은 함수를 호출하는 시점에 이름을 찾으므로, 맨 아래에서 main()을
부르기 전까지 모든 정의가 끝나 있으면 배치 순서는 자유롭다.
"""

import json
import time

DATA_FILE = 'data.json'

# 성능 측정 시 MAC 연산을 반복할 횟수 (과제 최소 기준 10회)
REPEAT_COUNT = 10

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


def main():
    """모드를 선택받아 실행한다.

    모드 1이 사용한 3x3 패턴/필터를 user_case에 보관했다가 모드 2의
    성능 분석에 넘긴다. 전역 변수 대신 이 함수만 값을 주고받아,
    모드 사이의 의존 관계가 한곳에서 드러나게 한다.
    """
    user_case = None
    print('=== Mini NPU Simulator ===')

    while True:
        print()
        print('[모드 선택]')
        print('1. 사용자 입력 (3x3)')
        print('2. data.json 분석')
        print('0. 종료')

        choice = input('선택: ').strip()

        if choice == '0':
            print('프로그램을 종료합니다.')
            return

        if choice == '1':
            user_case = run_user_mode()
            continue

        if choice == '2':
            if user_case is None:
                print('[안내] 3x3 성능 측정 기준이 없어 '
                      '모드 1을 먼저 진행합니다.')
                user_case = run_user_mode()

            run_json_mode(user_case)
            continue

        print('0, 1, 2 중에서 선택하세요.')


def run_user_mode():
    """모드 1: 사용자에게 3x3 필터 2개와 패턴을 입력받아 판정한다.

    성능 분석에서 3x3 기준으로 재사용할 수 있도록 (패턴, 필터 A)를 반환한다.
    """
    size = 3

    print_header(1, '필터 입력')
    filter_a = input_matrix('필터 A', size)
    print('저장된 필터 A')
    print_matrix(filter_a)

    print()
    filter_b = input_matrix('필터 B', size)
    print('저장된 필터 B')
    print_matrix(filter_b)

    print_header(2, '패턴 입력')
    pattern = input_matrix('패턴', size)
    print('저장된 패턴')
    print_matrix(pattern)

    print_header(3, 'MAC 결과')
    score_a = mac(pattern, filter_a)
    score_b = mac(pattern, filter_b)
    result = judge(score_a, score_b, 'A', 'B')

    avg_ms = measure_mac_time(pattern, filter_a)

    print(f'A 점수: {score_a}')
    print(f'B 점수: {score_b}')
    print(f'연산 시간(평균/{REPEAT_COUNT}회): {avg_ms:.4f} ms')

    if result == UNDECIDED:
        print(f'판정: 판정 불가 (|A-B| < {EPSILON})')
    else:
        print(f'판정: {result}')

    print_header(4, f'성능 분석 (평균/{REPEAT_COUNT}회)')
    print_performance_table([(size, avg_ms)])

    return pattern, filter_a


def print_header(number, title):
    """구역 제목을 일정한 형식으로 출력한다."""
    print()
    print('#' + '-' * 40)
    print(f'# [{number}] {title}')
    print('#' + '-' * 40)


def input_matrix(title, size):
    """size줄을 입력받아 size x size 행렬을 만든다.

    한 줄을 받을 때마다 바로 검사하고, 잘못된 줄은 그 줄만 다시 받는다.
    size줄이 모두 채워질 때까지 반복하므로 행 수는 항상 보장된다.
    """
    print(f'{title} ({size}줄 입력, 공백 구분)')

    matrix = []
    while len(matrix) < size:
        row = parse_row(input(), size)

        if row is None:
            print(f'입력 형식 오류: 각 줄에 {size}개의 숫자를 '
                  f'공백으로 구분해 입력하세요.')
            continue

        matrix.append(row)

    return matrix


def parse_row(text, size):
    """한 줄 문자열을 size개의 실수 리스트로 바꾼다.

    칸 개수가 다르거나 숫자로 바꿀 수 없으면 None을 반환한다.
    입력을 받는 일과 검사하는 일을 나눠, 검사 규칙만 따로 확인할 수 있게 한다.
    """
    tokens = text.split()
    if len(tokens) != size:
        return None

    row = []
    for token in tokens:
        try:
            row.append(float(token))
        except ValueError:
            return None

    return row


def print_matrix(matrix):
    """저장된 행렬을 확인용으로 출력한다."""
    for row in matrix:
        print('  ' + ' '.join(str(value) for value in row))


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


def measure_mac_time(pattern, filter_matrix, repeat=REPEAT_COUNT):
    """MAC 연산을 repeat번 반복하고 1회당 평균 시간(ms)을 반환한다.

    타이머를 반복문 바깥에 한 번만 걸어, perf_counter() 호출 비용이
    측정값에 섞이는 것을 줄인다. 반복문 안에는 MAC 연산 외에
    출력이나 리스트 조작을 넣지 않아 순수 연산 구간만 재도록 한다.
    """
    start = time.perf_counter()
    for _ in range(repeat):
        mac(pattern, filter_matrix)
    elapsed = time.perf_counter() - start

    return elapsed / repeat * 1000


def print_performance_table(rows):
    """[(크기, 평균 시간 ms)] 목록을 표 형태로 출력한다.

    한글은 터미널 폰트에 따라 차지하는 폭이 달라 숫자 칸이 어긋난다.
    표 안에는 영문 라벨만 두고 한글 설명을 표 위에 따로 적어 정렬을 보장한다.
    """
    print('Size = 크기 | Time = 평균 시간(ms) | Ops = 연산 횟수(N^2)')
    print('-' * 46)

    labels = (f'{size}x{size}' for size, _ in rows)

    print(f'{"Size":<6}' + ''.join(f'{label:>9}' for label in labels))
    print(f'{"Time":<6}' + ''.join(f'{avg_ms:>9.4f}' for _, avg_ms in rows))
    print(f'{"Ops":<6}' + ''.join(f'{size * size:>9}' for size, _ in rows))


def run_json_mode(user_case):
    """모드 2: data.json의 필터와 패턴을 읽어 일괄 판정한다."""
    data = load_json(DATA_FILE)
    if data is None:
        return []

    print_header(1, '필터 로드')
    filters = load_filters(data.get('filters'))

    print_header(2, '패턴 분석 (라벨 정규화 적용)')
    raw_patterns = data.get('patterns')
    results = analyze_patterns(raw_patterns, filters)

    print_header(3, f'성능 분석 (평균/{REPEAT_COUNT}회)')
    print_performance_table(
        collect_performance_rows(raw_patterns, filters, user_case))

    print_header(4, '결과 요약')
    print_summary(results)

    return results


def load_json(path):
    """JSON 파일을 읽어 딕셔너리로 반환한다. 실패하면 None을 반환한다.

    파일이 없거나 문법이 깨진 경우는 특정 케이스가 아니라 모드 전체가
    돌 수 없는 상황이므로, 예외를 그대로 띄우지 않고 안내 후 None을 준다.
    """
    try:
        with open(path, 'r', encoding='utf-8') as data_file:
            return json.load(data_file)
    except FileNotFoundError:
        print(f'오류: {path} 파일을 찾을 수 없습니다.')
    except json.JSONDecodeError as error:
        print(f'오류: {path} 파일의 JSON 형식이 올바르지 않습니다. ({error})')

    return None


def load_filters(raw_filters):
    """원본 filters를 표준 라벨 기준의 크기별 딕셔너리로 정리한다.

    {5: {'Cross': [[...]], 'X': [[...]]}, 13: {...}, 25: {...}} 형태로 만들어
    패턴 키에서 뽑은 숫자로 바로 필터를 찾을 수 있게 한다.
    """
    filters = {}

    if not isinstance(raw_filters, dict):
        print('오류: filters 항목이 없거나 형식이 올바르지 않습니다.')
        return filters

    for key, group in raw_filters.items():
        size = parse_size_key(key)
        if size is None or not isinstance(group, dict):
            print(f'✗ {key} 건너뜀 (필터 키 형식 오류)')
            continue

        matrices = {}
        for raw_label, matrix in group.items():
            label = normalize_label(raw_label)
            if label is None:
                print(f'✗ {key}.{raw_label} 건너뜀 (알 수 없는 라벨)')
                continue

            matrices[label] = matrix

        if CROSS not in matrices or X not in matrices:
            print(f'✗ {key} 건너뜀 (Cross/X 필터가 모두 필요합니다)')
            continue

        filters[size] = matrices
        print(f'✓ {key:<8} 필터 로드 완료 (Cross, X)')

    return filters


def parse_size_key(key):
    """'size_5' 또는 'size_5_1' 형태의 키에서 N을 뽑아낸다.

    형식이 맞지 않으면 None을 반환해 호출한 쪽에서 오류로 처리한다.
    """
    if not isinstance(key, str):
        return None

    parts = key.split('_')
    if len(parts) < 2 or parts[0] != 'size' or not parts[1].isdigit():
        return None

    return int(parts[1])


def normalize_label(raw_label):
    """'+', 'cross', 'x' 등의 표기를 표준 라벨(Cross / X)로 통일한다.

    데이터마다 라벨 표기가 다르면 비교할 때마다 조건문이 늘어나고
    실수하기 쉬우므로, 읽어 들이는 즉시 한 가지 표기로 통일한다.
    대응표에 없는 값이면 None을 반환해 호출한 쪽에서 오류로 처리한다.
    """
    if not isinstance(raw_label, str):
        return None

    return LABEL_TABLE.get(raw_label.strip().lower())


def analyze_patterns(raw_patterns, filters):
    """모든 패턴을 판정하고 결과 리스트를 반환한다."""
    results = []

    if not isinstance(raw_patterns, dict):
        print('오류: patterns 항목이 없거나 형식이 올바르지 않습니다.')
        return results

    for name, case in raw_patterns.items():
        result = analyze_pattern(name, case, filters)
        print_result(result)
        results.append(result)

    return results


def analyze_pattern(name, case, filters):
    """패턴 한 개를 검증하고 판정해 결과 딕셔너리를 반환한다.

    어떤 단계에서 걸리더라도 예외를 던지지 않고 FAIL 결과로 돌려주어,
    한 케이스의 문제가 전체 실행을 멈추지 않도록 한다.
    """
    size = parse_size_key(name)
    if size is None:
        return make_result(name, '키 형식 오류 (size_N_idx 형태가 아님)')

    if not isinstance(case, dict) or 'input' not in case:
        return make_result(name, '패턴 데이터 오류 (input 항목 없음)')

    pattern = case['input']
    pattern_size = get_size(pattern)
    if pattern_size is None:
        return make_result(name, '패턴 데이터 오류 (정사각 행렬이 아님)')

    if size not in filters:
        return make_result(name, f'필터 없음 (size_{size} 필터를 찾을 수 없음)')

    cross_filter = filters[size][CROSS]
    x_filter = filters[size][X]

    if not is_same_size(pattern, cross_filter):
        return make_result(
            name,
            f'크기 불일치 (패턴 {pattern_size}x{pattern_size}, '
            f'필터 {get_size(cross_filter)}x{get_size(cross_filter)})')

    expected = normalize_label(case.get('expected'))
    if expected is None:
        return make_result(
            name, f'라벨 오류 (알 수 없는 expected: {case.get("expected")!r})')

    cross_score = mac(pattern, cross_filter)
    x_score = mac(pattern, x_filter)
    verdict = judge(cross_score, x_score, CROSS, X)

    if verdict == expected:
        reason = ''
    elif verdict == UNDECIDED:
        reason = '동점 규칙'
    else:
        reason = f'판정 불일치 (판정 {verdict}, expected {expected})'

    return make_result(name, reason, cross_score, x_score, verdict,
                       expected, verdict == expected)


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


def make_result(name, reason, cross_score=None, x_score=None,
                verdict=None, expected=None, passed=False):
    """케이스 하나의 판정 결과를 담는 딕셔너리를 만든다."""
    return {
        'name': name,
        'cross_score': cross_score,
        'x_score': x_score,
        'verdict': verdict,
        'expected': expected,
        'passed': passed,
        'reason': reason,
    }


def print_result(result):
    """케이스 한 개의 판정 결과를 화면에 출력한다."""
    print(f'--- {result["name"]} ---')

    if result['verdict'] is None:
        print(f'FAIL: {result["reason"]}')
        return

    print(f'Cross 점수: {result["cross_score"]}')
    print(f'X 점수: {result["x_score"]}')

    mark = 'PASS' if result['passed'] else 'FAIL'
    line = (f'판정: {result["verdict"]} | '
            f'expected: {result["expected"]} | {mark}')

    if result['reason']:
        line += f' ({result["reason"]})'

    print(line)


def collect_performance_rows(raw_patterns, filters, user_case):
    """크기별 MAC 평균 시간을 측정해 [(크기, 평균 시간 ms)] 목록을 만든다.

    3x3은 모드 1에서 사용자가 입력한 패턴과 필터를 그대로 사용하고,
    나머지 크기는 data.json에서 읽은 실제 필터와 패턴으로 측정한다.
    """
    user_pattern, user_filter = user_case
    rows = [(3, measure_mac_time(user_pattern, user_filter))]

    for size in sorted(filters):
        pattern = find_pattern_by_size(raw_patterns, size)
        if pattern is None:
            print(f'! size_{size} 패턴이 없어 성능 측정에서 제외합니다.')
            continue

        rows.append((size, measure_mac_time(pattern, filters[size][CROSS])))

    return rows


def find_pattern_by_size(raw_patterns, size):
    """해당 크기의 패턴 중 첫 번째 것을 찾아 반환한다. 없으면 None."""
    if not isinstance(raw_patterns, dict):
        return None

    for name, case in raw_patterns.items():
        if parse_size_key(name) != size or not isinstance(case, dict):
            continue

        pattern = case.get('input')
        if get_size(pattern) == size:
            return pattern

    return None


def print_summary(results):
    """전체/통과/실패 개수와 실패 케이스 목록을 출력한다."""
    total = len(results)
    passed = sum(1 for result in results if result['passed'])

    print(f'총 테스트: {total}개')
    print(f'통과: {passed}개')
    print(f'실패: {total - passed}개')

    if total == passed:
        return

    print()
    print('실패 케이스:')
    for result in results:
        if result['passed']:
            continue

        detail = result['reason']
        # 점수 계산까지 간 케이스는 판정 결과를 함께 남겨 원인을 구분한다.
        if result['verdict'] is not None:
            detail += (f' (판정 {result["verdict"]}, '
                       f'expected {result["expected"]})')

        print(f'- {result["name"]}: {detail}')


if __name__ == '__main__':
    main()
