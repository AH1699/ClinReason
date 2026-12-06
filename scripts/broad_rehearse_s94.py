"""Rehearse all nine finite S94 windows with mock responses, never live consent.

Only this explicit offline test harness sequences windows. The live launcher
has no equivalent chain mode. Produces evidence on stdout, not paid authority.
"""
import argparse
import json
from pathlib import Path

from scripts import broad_envelope_s94 as s
from scripts import broad_launch_s94 as launch


def rehearse(root,directory):
    root=Path(root).resolve();directory=s.old.prior.previous.safe_directory(root,directory)
    s.require(not directory.exists(),"Fresh offline envelope required")
    f=s.checked_freeze(root);directory.mkdir(mode=0o700,parents=True,exist_ok=False)
    previous=[];evidence=[]
    for number in range(1,10):
        result=launch.supervise(root,directory/f"window-{number}",mode="offline_fixture",number=number,previous=previous)
        summary=result["replay"];journal=directory/f"window-{number}"/"journal"
        s.require(summary["report_verified"] and summary["terminal"]=="declared_window_complete"
            and summary["live_calls"]==0 and summary["new_settled_attempts"]==f["plan"]["windows"][number-1]["maximum_new_attempts"],"Full mocked window required")
        evidence.append({"directory":str(journal),"summary_sha256":s.sha(summary),"summary":summary,"exit_observation":result["exit_observation"]})
        previous.append(journal)
        print(json.dumps({"offline_window_completed":number,"settled":summary["new_settled_attempts"],"live_calls":0}),flush=True)
    return {"version":s.VERSION,"protocol_sha256":s.sha(f),"simulation_only":True,"live_calls":0,
        "windows":evidence,"total_simulated_requests":sum(x["summary"]["new_settled_attempts"] for x in evidence),
        "future_paid_windows_require_separate_approval":True,"paid_authority":False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);a=p.parse_args()
    with s.base.fixture_only():result=rehearse(Path(__file__).resolve().parents[1],a.directory)
    print(json.dumps({"final_rehearsal":result},separators=(",",":")))


if __name__=="__main__":main()
