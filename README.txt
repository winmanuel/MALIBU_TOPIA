MALIBU-TOPIA — revised computational annex
Author: Godwin Emmanuel Bandawa
Python 3.13.5. Run from this directory:
  python -m pip install -r requirements.txt
  python ip_calc.py
  python ip_figs.py
  python ip_verify.py

The primary risk calculation uses maximum-PGA interval probabilities over 100 years.
The alternative repeated-event calculation uses annual bin rates multiplied by 100.
The independent-marking lifetime damage probabilities remain supplementary diagnostics.
All assumptions and input parameters are retained from the report. The low-PGA extension
uses ten bins, matching the latest report consolidation. The reference_results directory
contains numerical outputs from the earlier revised report computation; verification is
numerical agreement, not independent engineering validation. Generated figures are redraws
and need not match report artwork exactly. Source map and section images are extracted
from the supplied report, not original vector or WEBP records. Keep any earlier original
source archive separately. The package does not include unrelated dashboard code.
