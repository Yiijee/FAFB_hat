
# mirror the hat bundles are combined them to make it symmetrical, save as pickle files

import flybrains
import navis
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from fafbseg import flywire
import plotly
import os
import sys
from pathlib import Path
from tqdm import tqdm

SRC_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SRC_DIR))
import un_tracked_scripts.HAT_FAFB as HAT


lineage_root = os.path.expanduser("/Volumes/lsa-mcdb-jclowney/lab/Computational_tools/FAFB_lineage_dev")

# read log csv
hemilineage_csv = pd.read_csv(SRC_DIR / "data" / "stage2_bundle_status.csv")


# iterate through each hemilineage
for i, row in tqdm(hemilineage_csv.iterrows(), total=hemilineage_csv.shape[0], desc="Processing hemilineages"):
    lineage_name = row["ito_lee_hemilineage"]
    hat =  HAT.hat_fafb(lineage_name, lineage_root)
    hat_bundle = hat._load_pkl(f"{lineage_name}_hat_bundles.pkl")
    hat_bundle_mirror = navis.mirror_brain(hat_bundle, template=flybrains.JRC2018U)
    combined_hat_bundle = navis.combine_neurons([hat_bundle, hat_bundle_mirror])
    hat._save_pkl(f"{lineage_name}_hat_bundles_sym.pkl", combined_hat_bundle)