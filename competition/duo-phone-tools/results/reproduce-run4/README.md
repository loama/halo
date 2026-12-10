# Run 4 reproduction proof

The job ran the default `reproduce.sh` command with the private Hub adapter. It verified revision `607f971f4e08fe43410fcfc543fcf80ce0825c97` and the adapter weight digest before evaluation. The image was `public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0` on one RTX PRO 6000. The job completed in 8 min 52 s of GPU running time. Estimated GPU usage was USD 0.41 at USD 2.75/hour. The timeout was 20 minutes. [HF proof job](https://huggingface.co/jobs/eduardolopezamaya/6b1aab3986bd7fc235422c35) [Job metadata](job.json)

| Suite | Base (%) | Run 4 (%) |
|---|---:|---:|
| 153 hand-written items | 80.6 | 97.4 |
| OOD v3 | 74.7 | 90.9 |
| Fresh seed 1 | 71.3 | 92.7 |

The evaluation used three greedy request seeds. OOD v3 here compares the base with run 4. The selection comparison uses run 3 and run 4. [Full report](report.txt) [Per-seed data](summary.json) [Selection verification](../verify-run4/README.md)
