# Shared AI-SFT and RL inputs

영문 입력 50,000개를 `split="train"`으로 확보했다. [queries.txt](queries.txt)는 읽기용, [queries.jsonl](queries.jsonl)은 실행 입력이다. B2 AI-SFT와 B3/B4 RL은 같은 입력과 고정 Teacher reference를 공유한다. 아직 Teacher reference나 Student 학습 결과는 없다.

[출처와 선정 방법](../../corpus/english_search_v2/README.md)에 따라 공개 원천 입력을 검색어 형태로 변환했다. RRD용 1,000개와 최종 후보 5,000개는 이 파일에 포함하지 않는다. Reference는 실제 Teacher 실행 후 `data/references/<version>/`에 저장한다. `queries.example.jsonl`은 수량에서 제외한 fixture다.
