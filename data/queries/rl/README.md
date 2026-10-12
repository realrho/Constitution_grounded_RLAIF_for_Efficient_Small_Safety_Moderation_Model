# RL training queries

`queries.jsonl`에 `split="train"`인 실제 검색어를 저장한다. B2 AI-SFT와 B3/B4 RL이 같은 입력·Teacher reference를 공유해야 RL의 추가 효과를 비교할 수 있다. reference는 `data/references/<version>/`에 별도로 생성한다.

[queries.example.jsonl](queries.example.jsonl)은 합성 형식 예시다. 실제 검색어와 원천 정보를 채운 뒤 전체 split을 함께 동결한다.
