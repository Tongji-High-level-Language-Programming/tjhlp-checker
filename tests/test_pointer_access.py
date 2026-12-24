from io import BytesIO

import pytest

from tjhlp_checker import ViolationKind, find_all_violations, load_config

CPP_CONTENT = """\
void test_cases(char* p, int len, int i) {
    // 合法的数组声明与形参声明
    char str[100];
    int a[10] = {0};

    // 合法的指针逐元素移动与直接解引用
    char* q = str;
    char c1 = *q;
    char c2 = *q++;
    char c3 = *++q;
    char c4 = *q--;
    char c5 = *--q;
    int v1 = *q + 1;
    int v2 = *q - '0';
    q = q + i;
    char c6 = *q;
    (void)(c1 + c2 + c3 + c4 + c5 + c6 + v1 + v2);

    // 1) 数组/指针下标访问（共 5 处 ARRAY_SUBSCRIPT_EXPR）
    str[0] = 'a';
    p[i] = 'b';
    i[p] = 'c';
    char* r = &str[0];
    int x = a[i];
    (void)(r + x);

    // 2) 含变量的指针偏移解引用（共 6 处 POINTER_OFFSET_DEREF）
    char d1 = *(p + i);
    char d2 = *(i + p);
    char d3 = *(p - i);
    char d4 = *(str + len - 1);
    char d5 = *(len - (q - str) - 1 + str);
    char d6 = *(p += i);
    (void)(d1 + d2 + d3 + d4 + d5 + d6);

    // 3) 纯常量指针偏移解引用（共 4 处，默认放行，allow_const_offset = false 时拦截）
    char e1 = *(q - 1);
    char e2 = *(q + 1);
    char e3 = *(q + (-1));
    char e4 = *(q += 1);
    (void)(e1 + e2 + e3 + e4);
}
"""


@pytest.fixture()
def cpp_file(tmp_path):
    cpp_file = tmp_path / "test_pointer_access.cpp"
    cpp_file.write_text(CPP_CONTENT, encoding="utf-8")
    return cpp_file


def test_disable_array_subscript_only(cpp_file):
    violations = find_all_violations(
        cpp_file,
        load_config(
            BytesIO(
                b"""\
[grammar]
disable_array = false
disable_array_subscript = true
"""
            )
        ),
    )
    assert len(violations) == 5
    assert all(vio.kind == ViolationKind.ARRAY_SUBSCRIPT for vio in violations)


def test_disable_array_takes_precedence_over_subscript(cpp_file):
    violations = find_all_violations(
        cpp_file,
        load_config(
            BytesIO(
                b"""\
[grammar]
disable_array = true
disable_array_subscript = true
"""
            )
        ),
    )
    # 2 个数组变量声明 + 5 个下标访问，全部沿用 ViolationKind.ARRAY
    assert len(violations) == 7
    assert all(vio.kind == ViolationKind.ARRAY for vio in violations)


def test_pointer_offset_deref_default_allow_const(cpp_file):
    violations = find_all_violations(
        cpp_file,
        load_config(
            BytesIO(
                b"""\
[grammar.pointer_offset_deref]
disable = true
"""
            )
        ),
    )
    assert len(violations) == 6
    assert all(vio.kind == ViolationKind.POINTER_OFFSET_DEREF for vio in violations)


def test_pointer_offset_deref_disallow_const(cpp_file):
    violations = find_all_violations(
        cpp_file,
        load_config(
            BytesIO(
                b"""\
[grammar.pointer_offset_deref]
disable = true
allow_const_offset = false
"""
            )
        ),
    )
    assert len(violations) == 10
    assert all(vio.kind == ViolationKind.POINTER_OFFSET_DEREF for vio in violations)
