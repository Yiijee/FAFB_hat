#!/bin/bash
                                       ## REQUIRED: #!/bin/bash must be on the 1st line
                                       ## and it must be the only string on the line
#SBATCH --job-name=bundle_3      ## Name of the job for the scheduler
#SBATCH --account=jclowney0            ## Your PI's uniqname plus 0,99, or other number
#SBATCH --partition=standard                ## name of the queue to submit the job to.
                                       ## Choose: standard, largemem, gpu, spgpu, debug
##SBATCH --gpus=1                                   ## if partition=gpu, number of GPUS needed
                                       ## make the directive = #SBATCH, not ##SBATCH 
#SBATCH --nodes=1                      ## number of nodes you are requesting
#SBATCH --ntasks=1                     ## how many task spaces do you want to reserve
#SBATCH --cpus-per-task=32              ## how many cores do you want to use per task
#SBATCH --time=03:00:00                ## Maximum length of time you are reserving the
                                       ## resources for (bill is based on time used)
#SBATCH --mem=36g                      ## Memory requested per core
#SBATCH --mail-user=yijiep@umich.edu   ## send email notifications to umich email listed
#SBATCH --mail-type=END                ## when to send email (standard values are:
                                       ## NONE,BEGIN,END,FAIL,REQUEUE,ALL.
                                       ## (See documentation for others)
#SBATCH --output=./%x-%j.log               ## send output and error info to the file listed
                                       ##(optional: different name format than default) 

#conda init bash
export CONDA_BASE=$(conda info --base)
source $CONDA_BASE/etc/profile.d/conda.sh

conda activate connectome

python src/stage2_bundle_refinement/grid_search_hat.py "DM3_CX_d1,DM3_CX_d2,DM3_CX_p,DM3_CX_v,DM3__prim,DM3_dorso_lateral,DM3_dorso_medial,DM4_CX_d1,DM4_CX_d2,DM4_CX_d3,DM4_CX_p,DM4_CX_v,DM4__prim,DM4_dorsal,DM4_ventral,DM5_central,DM5_ventral,DM6_IbSpsP,DM6__prim,DM6_central1"
