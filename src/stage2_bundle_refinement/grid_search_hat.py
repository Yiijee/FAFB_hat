import navis
import pandas as pd
import numpy as np
from pathlib import Path
import sys
from tqdm import tqdm

SRC_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SRC_DIR))
import un_tracked_scripts.HAT_FAFB as HAT

if __name__ == "__main__":
    # parameter grids
    b_range = [0.3, 0.5, 0.8, 1.0, 2.0, 3.0, 5.0]
    n_range = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]

    # take query from command line arguments, query is a list of hemilineages
    if len(sys.argv) > 1:
        query_list = sys.argv[1]
        query_list = query_list.split(',')
    else:
        raise ValueError("Please provide a hemilineage as a command line argument.")
    
    print(f"Query list: {[i for i in query_list]}")

    # load lineages

    hemilineage_df = pd.read_csv(SRC_DIR / 'data' / 'hemilineage_summary.csv')

    hemilineages = hemilineage_df['ito_lee_hemilineage'].values.tolist()

    mirror_neurons = []

    for h in hemilineages:
        hat = HAT.hat_fafb(h)
        mirror_neurons.append(hat.get_whole_neuron_dps(mirror=True, combine=True))
    print(f"Loaded {len(mirror_neurons)} hemilineages.")

    for query in query_list:
        # target = [h for h in hemilineages if h != query]
        print(f"Processing hemilineage: {query}")
        # get target mirror neurons
        target_mirror_neurons = [mirror_neurons[q] for q, h in enumerate(hemilineages) if h != query]

        hat = HAT.hat_fafb(query)
        mirror_query_neurons = hat.get_whole_neuron_dps(mirror=True, combine=True)
        mirror_query_CBF = hat._get_CBF_dps(mirror=True, combine=True)
        hat_bundles = []
        integrity = []
        with tqdm(total=len(b_range) * len(n_range), desc=f"Processing {query}") as pbar:
            for i, b in enumerate(b_range):
                for j, n in enumerate(n_range):
                    pbar.update(1)
                    try:
                        hat_bundle = hat.hat_bundle(bundle_diameter_ratio=b, neighbor_ratio=n)
                        hat_bundle.id = f"{query}_bdr_{b}_nratio_{n}"
                        hat_bundles.append(hat_bundle)
                        integrity.append(hat_bundle.points.size / mirror_query_CBF.points.size)
                    except ValueError as e:
                        print(f"Skipping {query} with bundle_diameter_ratio={b} and neighbor_ratio={n}: {e}")
                        continue
        if hat_bundles == []:
            print(f"No bundles generated for {query}. Need manual inspection.")
            continue
        self_scores = navis.nblast_smart(hat_bundles, mirror_query_neurons, progress=False)
        target_scores = navis.nblast_smart(hat_bundles, target_mirror_neurons, progress=False)
        integrity = pd.DataFrame({'integrity': integrity})
        # save scores
        self_scores.to_csv(f"{query}/{query}_self_scores.csv")
        target_scores.to_csv(f"{query}/{query}_target_scores.csv")
        integrity.to_csv(f"{query}/{query}_integrity.csv")

