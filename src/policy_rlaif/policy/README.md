# Policy

출처가 있는 정책을 검증하고 Teacher와 Student에 동일한 문맥을 제공한다. 기본값은 작은 연구 정책 전체를 제공하는 `FullPolicyRetriever`이며 의미 검색의 성능을 주장하지 않는다. 검색 알고리즘 교체는 별도 조건으로 기록한다.

`validation.py`는 정책 파일 hash, 출처 연결, 영문 표현, 검토 상태를 검사한다. JSON 형식 검증과 사람의 정책 승인은 별개다.
