# Reproduce the five-way comparison

Use an empty scratch directory outside the checkout. Allow about 3 GB for
dependencies, weights and intermediate files. The reference run used Python
3.12.13 on an Apple M4, PyTorch MPS float32, batches of 64 and four CPU threads.
CPU inference is supported by the model code but was not used for this report.
Small floating-point differences across backends can change ranks. Leave Python
assertions enabled. No account or live game data is required.

## Inputs

Run from the repository root. The external model definition and timing source
are executable Python, so inspect them and verify the pins before importing them.

```sh
set -e
T=$(mktemp -d)
python3.12 -m venv "$T/venv"
. "$T/venv/bin/activate"
python -m pip install -r requirements.txt
mkdir "$T/models"
HF=https://huggingface.co
RAW=https://raw.githubusercontent.com
curl -fsSL "$HF/datasets/artemlepin/chess-fraud/resolve/bd2804f268bf07c306217929db9b8dda5803392b/data/chess_fraud/full.parquet" -o "$T/full.parquet"
curl -fsSL "$HF/UofTCSSLab/Maia3-79M/resolve/a107d6ceb7b298cb04ae1da4edffe2939858b894/maia3-79m.pt" -o "$T/maia.pt"
curl -fsSL "$HF/UofTCSSLab/Maia3-23M-ponder/resolve/34ec2be9d651102e4ad0e9eda3d838acd69f5f9a/maia3-23m-ponder.pt" -o "$T/ponder.pt"
for f in models.py model_registry.py; do
  curl -fsSL "$RAW/daniel-monroe/maia3/95c0985aacb62bcaeedc30c3a9bbddfb43f91dd0/maia3/$f" -o "$T/$f"
done
for f in tempo.py rhythm.py models/tempo.json; do
  curl -fsSL "$RAW/Dash1971/open-human-timing/a46bbb13553588ed773b95ad7753d95ec8152a51/$f" -o "$T/$f"
done
python - "$T" <<'PY'
from pathlib import Path
import sys
from inputs import HASHES, verify
for name in HASHES:
    verify(Path(sys.argv[1]) / ('models' if name == 'tempo.json' else '.') / name)
PY
```

## Run

In the same shell, use `cpu` instead of `mps` on a CPU-only machine.

```sh
export PYTHONPATH="$T"
python -m unittest -v
python extract.py "$T" mps
python compare.py "$T" "$T/results"
diff -ru results "$T/results"
```

The extraction replays 38,510 half-moves, checks the clocks and excludes 8,080
opening plies, 2,020 more without engine choices and 350 forced replies. It saves
a private working file with 28,060 predictions and the Ponder bucket centers.
The second command after extraction recomputes the timing summaries, all player
holdouts, paired intervals and the sensitivity analysis. Only the three aggregate
CSVs belong in version control. Discard the scratch directory after comparison.

## Sources and rights

* [Linich et al., ChessFraud](https://github.com/artem-lepin-ml/chess-fraud)
  and the [controlled tournament data](https://huggingface.co/datasets/artemlepin/chess-fraud)
  under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We reconstructed
  boards, selected moves, scored predictions and aggregated by game side. Stockfish
  choices and centipawn losses come directly from that release.
* [Open Human Timing](https://github.com/Dash1971/open-human-timing/tree/a46bbb13553588ed773b95ad7753d95ec8152a51)
  supplies the Tempo v1 table and sampler. The encoding follows
  [Mute Chess](https://github.com/Dash1971/mute-chess/blob/d74d4c48ec879e4a9761132ffddafa4f2b044f88/lila-adapter/maia_worker.py)
  and [CSSLab/maia3](https://github.com/CSSLab/maia3).
* [Maia3 model implementation](https://github.com/daniel-monroe/maia3/tree/95c0985aacb62bcaeedc30c3a9bbddfb43f91dd0),
  [79M policy](https://huggingface.co/UofTCSSLab/Maia3-79M) and
  [23M Ponder](https://huggingface.co/UofTCSSLab/Maia3-23M-ponder) remain external.
  The project license applies to our code. No external model weights or game
  records are redistributed.
