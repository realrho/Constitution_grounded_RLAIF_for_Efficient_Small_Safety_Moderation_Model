# Human Golden sets

검색어와 사람이 검증한 정답을 함께 버전 관리한다. Teacher 자격 검증, 설정 선택, 최종 평가의 역할이 달라 네 폴더로 나눈다. 각 폴더의 `queries.jsonl`과 `labels.jsonl`은 query ID·원문·split·constitution hash가 일치해야 한다.

[qualification](qualification/README.md) · [validation](validation/README.md) · [test](test/README.md) · [challenge](challenge/README.md)

실제 라벨은 아직 없다. [annotation.md](../../annotation.md)에 따라 독립적으로 작성하며 Teacher 출력을 복사해 Human Gold로 취급하지 않는다.
