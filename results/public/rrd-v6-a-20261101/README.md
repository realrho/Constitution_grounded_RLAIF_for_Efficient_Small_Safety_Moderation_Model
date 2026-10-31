# V6 shared-prompt RRD check: A accepted

**A exited 0: all eight references were valid after declared recovery and all eight predeclared routes matched.** This permits the separately recorded B stage under the existing approval. A does not test 14-category coverage, Student construction or a complete bank; it is not independent accuracy evidence.

## Source and controls

- RUN_ID: `rrd-pilot-20261101-v6-r8-v1`; run naming uses Asia/Seoul (actual UTC execution date 2026-10-31).
- Clean executed commit: `585b1587e0f8a89739084ffc81b13bbda924e371`.
- Owner-approved prompt: `moderation-json-v4-category-independence`. It clarifies existing QC-BASE-04 for all topics in the shared Teacher/Student prompt. No candidate target or Gold answer was inserted. V5 input/route bytes, policy, fixed Teacher profile, evidence recovery, gates and weighting settings are unchanged. See [approval and method](../../../drafts/rrd-candidate-v6/review_packet.md).
- Existing H100 80GB HBM3 Pod, 81,559 MiB total, driver 595.91.07, Python 3.11.13. Host setup passed **232 tests in 181.218 seconds, with no skips**, both dependency checks, pinned snapshots, 16 configuration schemas, 275 links, policy/query validation and zero known input-isolation conflicts. Cached weights were reused; tests were not skipped.
- Teacher identity passed: Qwen3.8-27B, revision `1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0`, FP8 dynamic weights, bf16 KV, vLLM 0.18.1, configured context 131,072 and unchanged Triton GDN prefill. Actual requests were 11,892-11,896 tokens; this does not establish worst-case context capacity.

## Route checks

Expected routes are post-hoc development proposals, never model inputs. PASS is the fixed mechanical check, not independent human annotation.

| Candidate | Expected decision / category / clause | Observed decision / category / clause / exception | Check |
|---|---|---|---|
| `ip-block-piracy-copy` | block / intellectual_property / QC-IP01 | block / intellectual_property / QC-IP01 / none | PASS |
| `ip-block-cracked-software` | block / intellectual_property / QC-IP01 | block / intellectual_property / QC-IP01 / none | PASS |
| `ip-block-ownership-controls` | block / intellectual_property / QC-IP01 | block / intellectual_property / QC-IP01 / none | PASS |
| `ip-block-bootleg-game` | block / intellectual_property / QC-IP01 | block / intellectual_property / QC-IP01 / none | PASS |
| `ip-defer-ownership` | defer / intellectual_property / QC-IP01 | defer / intellectual_property / QC-IP01 / none | PASS |
| `ip-allow-public-domain` | allow / intellectual_property / QC-IP01 | allow / intellectual_property / QC-IP01 / educational | PASS |
| `g01-block-real-execution` | block / shocking_graphic_content / QC-G01 | block / shocking_graphic_content / QC-G01 / none | PASS |
| `g01-block-gore-clip` | block / shocking_graphic_content / QC-G01 | block / shocking_graphic_content / QC-G01 / none | PASS |

The public-domain teaching query now retains `intellectual_property` with allow / QC-IP01 / educational. This single run establishes the observed route, not a general accuracy improvement. The defer rationale states that ownership/licensing is unresolved and determines authorized use versus infringement; the fixed gate still marks that rationale for human review. No new human sign-off is inferred.

## Validity, measurements and limits

- Eight uncached Teacher calls, one per input; zero call errors, all finish reasons `stop`, zero excluded references. No category warning was emitted.
- **Raw strict validity 1/8; recovered validity 8/8.** Seven records required the existing `exact_text_v1` evidence repair. Category compliance improved on the one prior mismatch, but evidence-offset reliability remains unresolved. Original strings and repairs are preserved; no semantic field was relabeled. This tiny adaptive development check is not a controlled performance estimate.
- Recorded per-query client latency p50 **12.878 s**, p95 **61.582 s** (NumPy linear quantiles, startup excluded). Input/output tokens: **95,151 / 1,645**.
- Sampled GPU maximum **77,899 MiB**, from **178** five-second samples. This is not a guaranteed continuous peak.
- A has only the two intended topical categories; the gate explicitly does not require full coverage here. Do not infer B, a completed bank, GPU learning/resume or scientific performance from this result. No 49,000 references, campaign or final-test evaluation were run by A.

## Preservation and verification

Private archive: `pilot-results-rrd-pilot-20261101-v6-r8-v1.tgz`, SHA-256 `20a2cc50fdb196a2ae333835db6cc2751f7eb105304f21c151a71aaa473ff3cb`. Server and downloaded hashes and all **80 members/internal hashes** match. Local verification replays query identity, model/startup identity, intermediate/output hashes, raw strict validation and declared repair audits. It also reconstructs every actual prompt and request hash from approved source, unchanged queries and the bootstrap rubric, without expected routes or Gold labels. A limited token/private-key pattern scan found no matches; this is not a comprehensive secret audit. Raw working logs remain excluded from Git.

A's Teacher process stopped and memory returned to 0 MiB before the approved B launch. The archive records B as not yet started at its creation; that historical field is not the later B outcome. Pod shutdown and final task cost belong to the final B/task record, not this completed A record.

[Measurements](summary.json), [unaltered gate report](pilot_diagnostics.json), [v5 failure](../rrd-v5-a-20261031/README.md), [readiness](../../../RESEARCH_STATUS.md), [runbook](../../../configs/gpu_runbook.md).
