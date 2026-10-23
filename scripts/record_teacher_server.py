"""Record local Linux vLLM startup evidence without exposing environment secrets."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from policy_rlaif.io import read_json, write_json
from policy_rlaif.models.service import ServiceConfig


def main() -> None:
    """Bind a live endpoint to observed precision, revision, process and snapshot hashes.

    Requires a controlled local launcher and immutable startup evidence. This attests
    local configuration; it is not a cryptographic proof of arbitrary remote weights.
    Missing/mismatched evidence raises before any Teacher artifact can be generated.
    """
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("profile","process","log","snapshot","out"):
        parser.add_argument("--"+name,type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():
        parser.error("identity output exists; choose a new path")
    profile=ServiceConfig.model_validate(read_json(args.profile))
    profile.validate_ready()
    identity=profile.teacher_identity()
    process=read_json(args.process)
    pid=process["pid"]
    os.kill(pid,0)
    actual_command=Path(f"/proc/{pid}/cmdline").read_bytes().replace(bytes([0]),b" ").decode()
    for option,value in (("--revision",profile.revision),("--quantization","fp8"),("--dtype","bfloat16"),("--kv-cache-dtype","auto")):
        if f"{option} {value}" not in actual_command:
            raise ValueError("live process does not match required launch option: "+option)
    if profile.max_model_len is not None:
        arguments = Path(f"/proc/{pid}/cmdline").read_bytes().decode().split("\0")
        if ("--max-model-len" not in arguments or
                arguments[arguments.index("--max-model-len") + 1] != str(profile.max_model_len)):
            raise ValueError("live process does not match configured context capacity")
    log=args.log.read_text()
    required=[profile.revision, "dtype=torch.bfloat16", "quantization=fp8", "kv_cache_dtype=auto",
              "Fp8OnlineLinearMethod", "Application startup complete", "v"+profile.vllm_version]
    if any(value not in log for value in required):
        raise ValueError("startup has not established the required serving identity")
    snapshot=args.snapshot.resolve()
    if snapshot.name!=profile.revision or str(snapshot) not in log:
        raise ValueError("loaded snapshot differs from the pinned revision")
    headers={}
    if secret:=os.environ.get(profile.api_key_env):
        headers["Authorization"]="Bearer "+secret
    request=Request(profile.base_url.rstrip("/")+"/models",headers=headers)
    with urlopen(request,timeout=20) as response:
        models=json.loads(response.read())["data"]
    served=profile.served_model or profile.model
    if served not in {item["id"] for item in models}:
        raise ValueError("endpoint serves a different model name")
    evidence=args.out.with_suffix(".startup.log")
    evidence.write_text(log)
    report={"model":profile.model,"revision":profile.revision,**identity,
            "process_id":pid,"process_start_ticks":Path(f"/proc/{pid}/stat").read_text().rsplit(")",1)[1].split()[19],
            "startup_log":str(evidence.resolve()),"startup_log_sha256":hashlib.sha256(evidence.read_bytes()).hexdigest(),
            "snapshot":str(snapshot),"identity_files_sha256":{
                name:hashlib.sha256((snapshot/name).read_bytes()).hexdigest()
                for name in ("config.json","model.safetensors.index.json")},
            "kv_dtype_evidence":"vLLM auto follows model dtype=torch.bfloat16; FP8 applies to weights",
            "models_endpoint_ids":[item["id"] for item in models]}
    if profile.max_model_len is not None:
        report["max_model_len"] = profile.max_model_len
    write_json(args.out,report)
    print(json.dumps({key:report[key] for key in ("model","revision","served_precision","quantization","kv_cache_dtype","vllm_version")},indent=2))


if __name__=="__main__":
    main()
