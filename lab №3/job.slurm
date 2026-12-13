#!/bin/bash
#SBATCH --job-name=lab3_mpi
#SBATCH --time=00:15:00
#SBATCH --partition=batch
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=8
#SBATCH --output=slurm-%j.out

module load intel/mpi5

rm -f mpi_korolev_report.csv

for np in 1 2 4 8
do
    echo "=== Запуск на $np процессах ==="
    mpirun -np $np ./lab3_mpi
done
