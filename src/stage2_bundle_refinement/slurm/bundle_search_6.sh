#!/bin/bash
                                       ## REQUIRED: #!/bin/bash must be on the 1st line
                                       ## and it must be the only string on the line
#SBATCH --job-name=bundle_6      ## Name of the job for the scheduler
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

python src/stage2_bundle_refinement/grid_search_hat.py "MBp3,MBp4,MD0__prim,MD3,MD_SA1,MX0__prim,MX12,MX12__prim,MX3,MX7,MX7__prim,PBp1,PSa1,PSp1,PSp2,PSp3,SIPa1_dorsal,SIPa1_ventral,SIPp1,SLPa&l1_anterior"
