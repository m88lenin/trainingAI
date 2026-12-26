from solution import normalize_requirement

def test_normalize_requirement():
    assert normalize_requirement('  hello  ') == 'hello'
    assert normalize_requirement('') == ''
