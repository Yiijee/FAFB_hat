import flybrains
import json
import navis
import os
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from fafbseg import flywire
import types
import pickle as pkl
# make sure the flywire token has been save in ~/.cloudvolume/secrets/global.daf-apis.com-cave-secret.json
flywire.set_default_dataset("flat_783") 



class hat_fafb():
    """This class will create a folder with the name of the hemileage in the root path. 
    The folder will be structured as follows:
    root_path/hemileage/
        ├── hemileage_meta.csv
        ├── hemileage_meshes.pkl
        ├── hemileage_CBF_meshes.pkl
        ├── JRC2018U_hemileage_meshes.pkl
        ├── JRC2018U_hemileage_CBF_meshes.pkl
        ├── JRC2018U_hemileage_meshes.nrrd
        ├── ......
    The general naming convention is <space>_<hemileage>_<type>.<extension>
    File will only be created when they are required.

    ito_lee_hemilineage is used to search for the hemileage metadata in the flybrains database.

    """
    def __init__(self, hemileage: str, root_path: str = None):
        
        if not isinstance(hemileage, str):
            raise TypeError("hemileage must be a string")
        self.hemileage = hemileage
        # set current working directory as root path if not provided
        if root_path is None:
            self.root_path = os.getcwd()
        else:
            if not isinstance(root_path, str):
                raise TypeError("root_path must be a string")
            self.root_path = root_path

        # check if a folder with named with hemileage exists
        if not os.path.exists(os.path.join(self.root_path, self.hemileage)):
            # create the folder if it does not exist
            os.makedirs(os.path.join(self.root_path, self.hemileage))

        # check if hemileage metadata exists
        self.hemilineage_meta_file = f'{self.hemileage}_meta.csv'
        _, self.hemi_neuron_ids = self._get_hemileage_meta(self.hemilineage_meta_file)

        # # check if neuron meshes exist
        # self.neuron_meshes_file = f'{self.hemileage}_meshes.pkl'
        # if not self._file_exists(self.neuron_meshes_file):
        #     _ = self._get_hemileage_mesh(self.neuron_meshes_file, self.hemi_neuron_ids)

        
        # # other attributes
        self.CBF = False
        # self.threshold = 0.1
        self.downsampling_factor = 0
        self.templates = []
        # self.CBF_neuron_meshes_file = None
        # self.template = None
        # self.registered_neuron_meshes_file = None
        # self.registered_CBF_neuron_meshes_file = None
        # self.neuron_meshes_nrrd_file = None
        # self.CBF_neuron_meshes_nrrd_file = None
        if self._file_exists(os.path.join(self.root_path, self.hemileage, f'{self.hemileage}_attributes.json')):
            # load the attributes from the json file
            self.load_attributes()

        # # # save the attributes to a json file
        self.update_attributes() 



    
    def update_attributes(self, new_attributes: dict = None):
        """
        Save current attributes to a json file in the hemileage directory.
        """
        attributes = {
            "hemileage": self.hemileage,
            "root_path": self.root_path,
            "hemilineage_meta_file": self.hemilineage_meta_file,
            "hemi_neuron_ids": self.hemi_neuron_ids.tolist() if isinstance(self.hemi_neuron_ids, np.ndarray) else self.hemi_neuron_ids,
            "CBF": self.CBF,
            "downsampling_factor": self.downsampling_factor,
            "templates": self.templates
        }
        if new_attributes is not None:
            if not isinstance(new_attributes, dict):
                raise TypeError("new_attributes must be a dictionary")
            attributes.update(new_attributes)
        attributes_file = os.path.join(self.root_path, self.hemileage, f'{self.hemileage}_attributes.json')
        with open(attributes_file, 'w') as f:
            json.dump(attributes, f, indent=4)
    def load_attributes(self):
        """
        Load attributes from a json file in the hemileage directory.
        """
        attributes_file = os.path.join(self.root_path, self.hemileage, f'{self.hemileage}_attributes.json')
        if not os.path.exists(attributes_file):
            raise FileNotFoundError(f"Attributes file {attributes_file} does not exist.")
        with open(attributes_file, 'r') as f:
            attributes = json.load(f)
        for key, value in attributes.items():
            if not hasattr(self, key):
                setattr(self, key, value)
    def _save_pkl(self, file_name: str, data):
        """
        Save data to a pickle file in the hemileage directory.
        """
        with open(os.path.join(self.root_path, self.hemileage, file_name), 'wb') as f:
            pkl.dump(data, f)
    def _load_pkl(self, file_name: str):
        """
        Load data from a pickle file in the hemileage directory.
        """
        with open(os.path.join(self.root_path, self.hemileage, file_name), 'rb') as f:
            return pkl.load(f)

    def _file_exists(self, file_name: str):
        """
        Check if a file exists in the hemileage directory.
        """
        return os.path.exists(os.path.join(self.root_path, self.hemileage, file_name))
        
    def _get_hemileage_meta(self, file_path: str):
        """
        Get hemileage metadata from the flybrains database.
        """
        if not self._file_exists(file_path):
            # get hemileage metadata from the flybrains database
            NC = flywire.NeuronCriteria
            hemi_meta_df = flywire.search_annotations(NC(ito_lee_hemilineage=self.hemileage))
            # save the metadata to a csv file
            hemi_meta_df.to_csv(os.path.join(self.root_path, self.hemileage, file_path), index=False)
        else:
            # load the hemileage metadata from the csv file
            hemi_meta_df = pd.read_csv(os.path.join(self.root_path, self.hemileage, file_path))

        root_ids = hemi_meta_df['root_id'].values

        return hemi_meta_df, root_ids
    
    def _get_neuron_mesh(self,file_path, downsampling_factor = 0):
        """
        Get the mesh of a neuron from the flywire database.
        """
        def assign_soma_pos(neuron_id):
            soma = flywire.get_somas(neuron_id)
            if soma.empty:
                return None
            return soma['pt_position'].values[0]
        neuron_id = self.hemi_neuron_ids  # assuming we want the mesh of the first neuron in the hemileage
        if not self._file_exists(file_path):
            # get the meshes of the neurons from the flybrains database
            neuron_meshes = flywire.get_mesh_neuron(neuron_id, lod=3)
            if downsampling_factor > 0:
                self.downsampling_factor = downsampling_factor
                self.update_attributes()
                neuron_meshes = navis.downsample_neuron(neuron_meshes, downsampling_factor=downsampling_factor)
            neuron_meshes.set_neuron_attributes(assign_soma_pos, 'soma_pos')
            # save the meshes to a pickle file
            self._save_pkl(file_path, neuron_meshes)
        else:
            # load the neuron meshes from the pickle file
            neuron_meshes = self._load_pkl(file_path)
        return neuron_meshes
    
    def _mesh_CBF(self, file_path: str, update: bool = False):

        neuron_meshes = self._get_neuron_mesh(f"{self.hemileage}_meshes.pkl")
        if self._file_exists(file_path) and not update:
            CBF_neuron_meshes = self._load_pkl(file_path)
        else:
            # get the meshes of the CBF neurons from the flybrains database
            CBF_neuron_meshes = navis.longest_neurite(neuron_meshes, reroot_soma=True)
            # save the meshes to a pickle file
            self._save_pkl(file_path, CBF_neuron_meshes)
        self.CBF = True
        self.update_attributes()
        return CBF_neuron_meshes

    # combined into _save_nrrd to save memory
    # def _combine_voxels(self, voxel_neuron_list):
    #     sample_neuron = voxel_neuron_list[0].copy()
    #     combined_grid = sample_neuron.grid
    #     for voxel_neuron in voxel_neuron_list[1:]:
    #         combined_grid = np.logical_or(combined_grid, voxel_neuron.grid)
    #     sample_neuron.grid = combined_grid
    #     return sample_neuron
    
    def _save_nrrd(self, file_path: str, neuron_meshes):
        bbox = np.array(flybrains.JRC2018U.boundingbox).reshape(3,2)
        # save some memory by voxelizing individual neuron
        # initiate grid from the first neuron mesh
        combined_grid = None
        for neuron in neuron_meshes:
            neuron = navis.voxelize(neuron, pitch=0.38, bounds=bbox)
            if combined_grid is None:
                combined_grid = neuron.grid
            else:
                combined_grid = np.logical_or(combined_grid, neuron.grid)
        neuron.grid = combined_grid
        # also save a z-projection of the voxelized neuron as a 2D png image
        z_projection = neuron.grid.max(axis=2)
        plt.imshow(z_projection.T, cmap='gray')
        plt.axis('off')
        # change image orientation to match the flywire orientation
        # exchange x and y axes
        plt.savefig(os.path.join(self.root_path, self.hemileage, 
                                 file_path.replace('.nrrd', '.png')), bbox_inches='tight', 
                                 pad_inches=0)
        plt.close()
        saving_path = os.path.join(self.root_path, self.hemileage, file_path)
        navis.write_nrrd(neuron, saving_path)

    def get_registered_meshes(self, file_path: str, downsampling_factor: int = 10, update: bool = False,
                        template: str = "JRC2018U", source: str = "FLYWIRE"):
        """
        Register the neuron meshes to a template.
        Assuming the templates have been downloaded as discribed in navis_flybrains documentation.
        """
        nrrd_file_path = file_path.replace('.pkl', '.nrrd')
        if not isinstance(template, str):
            raise TypeError("template must be a string")
        if template not in self.templates:
            # add the template to the list of templates
            self.templates.append(template)
        if self._file_exists(file_path) and not update:
            registered_meshes = self._load_pkl(file_path)
            if not self._file_exists(nrrd_file_path):
                # save the registered meshes as a nrrd file
                self._save_nrrd(nrrd_file_path, registered_meshes)
            return registered_meshes
        elif "CBF" in file_path:
            # get the CBF neuron meshes
            neuron_meshes = self._mesh_CBF(f"{self.hemileage}_CBF_meshes.pkl", update=update)
        else:
            # get the neuron meshes
            neuron_meshes = self._get_neuron_mesh(f"{self.hemileage}_meshes.pkl", downsampling_factor=downsampling_factor)
        registered_meshes = navis.xform_brain(neuron_meshes, source=source, target=template)
        self._save_pkl(file_path, registered_meshes)
        nrrd_file_path = file_path.replace('.pkl', '.nrrd')
        self._save_nrrd(nrrd_file_path, registered_meshes)
        self.update_attributes()
        return registered_meshes

    def register_meshes(self, CBF: bool = False, downsampling_factor: int = 10, update: bool = False,
                        template: str = "JRC2018U", source: str = "FLYWIRE"):
        file_path = f"{self.hemileage}_registered_meshes.pkl"
        if CBF:
            file_path = f"{self.hemileage}_CBF_registered_meshes.pkl"
        registered_meshes = self.get_registered_meshes(file_path, downsampling_factor=downsampling_factor, update=update,
                                                       template=template, source=source)
        return file_path, registered_meshes
    
    def get_whole_neuron_dps(self, mirror: bool = False, combine: bool = True):
        """
        Get the whole neuron meshes with downsampled points.
        """
        if mirror:
            file_path = f"{self.hemileage}_whole_registered_dps_mirror.pkl"
        else:
            file_path = f"{self.hemileage}_whole_registered_dps.pkl"
        if self._file_exists(file_path):
            whole_neuron_dps = self._load_pkl(file_path)
        else:
            whole_neuron_dps = navis.make_dotprops(self.get_registered_meshes(f"{self.hemileage}_registered_meshes.pkl", update=False),
                                                   k=100, resample=0.38)
            if mirror:
                whole_neuron_dps = navis.mirror_brain(whole_neuron_dps, template=self.templates[0])
            if combine:
                whole_neuron_dps = navis.combine_neurons(whole_neuron_dps)
                whole_neuron_dps.name = self.hemileage
                whole_neuron_dps.id = f"{self.hemileage}_whole"

            self._save_pkl(file_path, whole_neuron_dps)
        return whole_neuron_dps
    
    def _get_CBF_dps(self, mirror: bool = False, combine: bool = False):
        """
        Get the CBF neuron meshes with downsampled points.
        """
        if mirror:
            file_path = f"{self.hemileage}_CBF_registered_dps_mirror.pkl"
        else:
            file_path = f"{self.hemileage}_CBF_registered_dps.pkl"
        if self._file_exists(file_path):
            CBF_dps = self._load_pkl(file_path)
        else:
            CBF_neuron_meshes = self.get_registered_meshes(f"{self.hemileage}_CBF_registered_meshes.pkl", update=False)
            CBF_dps = navis.make_dotprops(CBF_neuron_meshes, k=100, resample=0.38)
            if mirror:
                CBF_dps = navis.mirror_brain(CBF_dps, template=self.templates[0])
            if combine:
                CBF_dps = navis.combine_neurons(CBF_dps)
                CBF_dps.name = self.hemileage
                CBF_dps.id = f"{self.hemileage}_CBF"

            self._save_pkl(file_path, CBF_dps)
        return CBF_dps

    def _neuron_clustering(self, neuron_list, meta_data):
        """
        Cluster the neurons based on the metadata.
        """
        if not isinstance(neuron_list, navis.NeuronList):
            raise TypeError("neuron_list must be a navis.NeuronList")
        if not isinstance(meta_data, pd.DataFrame):
            raise TypeError("meta_data must be a pandas DataFrame")
        neuron_clusters = []
        for side in meta_data['side'].unique():
            side_ids = meta_data[meta_data['side'] == side]['root_id'].values
            if len(side_ids) > 0:
                neuron_clusters.append(navis.NeuronList([n for n in neuron_list if n.id in side_ids]))
        return neuron_clusters

    def _assess_diameter(self, neuron_list):
        """
        Assess the diameter of the neuron bundles.
        """
        diameters = []
        for i in range(len(neuron_list)):
            query_n = neuron_list[i]
            distances = []
            for j in range(len(neuron_list)):
                if i != j: 
                    results = query_n.dist_dots(neuron_list[j])
                    distances.append(results[0])
            distances = np.stack(distances)
            bundle_diameter = np.min(np.max(distances, axis=0))
            # if a neuron is at the center, the estimated distance is radius
            # if a neuron is at the periphery, the estimated distance is the diameter
            # let's use the median
            diameters.append(bundle_diameter)
        return np.median(diameters)

    def _detect_bundle(self, neuron_list,bundle_diameter, bundle_diameter_ratio: float = 0.5,
                       neighbor_ratio: float = 0.3):
        """ Detect bundles in the neuron list based on the bundle diameter ratio and neighbor ratio.
        """
        bundle_neurons = []
        for i in range(len(neuron_list)):
            query_n = neuron_list[i]
            distances = []
            for j in range(len(neuron_list)):
                if i != j: 
                    results = query_n.dist_dots(neuron_list[j])
                    distances.append(results[0])
            distances = np.stack(distances)
            threshold = bundle_diameter * bundle_diameter_ratio
            nearby_neurons = np.sum(distances < threshold, axis=0)
            query_bundle = query_n.copy()
            min_nearby_neurons = max(len(neuron_list) * neighbor_ratio, 2)

            query_bundle.points = query_n.points[nearby_neurons >= min_nearby_neurons]
            query_bundle.vect = query_n.vect[nearby_neurons >= min_nearby_neurons]
            if len(query_bundle.points) > 0:
                bundle_neurons.append(query_bundle)
        return navis.NeuronList(bundle_neurons)
    
    def hat_bundle(self, bundle_diameter_ratio: float = 0.5, neighbor_ratio: float = 0.3,
                   save: bool = False):
        CBF_dps = self._get_CBF_dps(mirror=False, combine=False)
        hemi_meta_df, _ = self._get_hemileage_meta(self.hemilineage_meta_file)
        CBF_clusters = self._neuron_clustering(CBF_dps, hemi_meta_df)

        diameters = []
        for cluster in CBF_clusters:
            diameter = self._assess_diameter(cluster)
            diameters.append(diameter)

        global_diameter = np.mean(diameters)
        print(f"Lineage:{self.hemileage} Global diameter: {global_diameter}")
        bundles = []
        for cluster in CBF_clusters:
            bundle = self._detect_bundle(cluster, global_diameter, bundle_diameter_ratio=bundle_diameter_ratio,
                                         neighbor_ratio=neighbor_ratio)
            if len(bundle) > 0:
                bundles.append(bundle)
        if len(bundles) == 0:
            raise ValueError("No bundles detected. Please check the bundle_diameter_ratio and neighbor_ratio parameters.")
        hat = navis.combine_neurons(bundles)
        hat.name = self.hemileage
        hat.id = f"{self.hemileage}_hat_bundles"
        if save:
            hat_file_path = os.path.join(self.root_path, self.hemileage, f'{self.hemileage}_hat_bundles.pkl')
            self.update_attributes({
                "bundle_diameter_ratio": bundle_diameter_ratio,
                "neighbor_ratio": neighbor_ratio
            })
            self._save_pkl(hat_file_path, hat)
        return hat
        
                


        
