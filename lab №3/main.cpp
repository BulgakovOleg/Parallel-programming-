#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <cstdlib>
#include <random>
#include <iomanip>
#include <mpi.h>

bool generator(const std::string& filename, int N) {
    std::ofstream file(filename);
    if (!file.is_open()) return false;
    file.precision(2);
    file << std::fixed;

    std::random_device rd;
    std::mt19937 gen(rd());
    std::uniform_real_distribution<double> dis(1.0, 100.0);

    for (int i = 0; i < N; ++i) {
        for (int j = 0; j < N; ++j) {
            file << dis(gen) << (j == N - 1 ? "" : " ");
        }
        file << "\n";
    }
    return true;
}

bool readMatrix(const std::string& filename, std::vector<double>& matrix, int N) {
    std::ifstream file(filename);
    if (!file.is_open()) return false;
    matrix.resize(static_cast<size_t>(N) * N);
    for (int i = 0; i < N * N; ++i) {
        if (!(file >> matrix[i])) return false;
    }
    return true;
}

bool writeMatrix(const std::string& filename, const std::vector<double>& matrix, int N) {
    std::ofstream file(filename);
    if (!file.is_open()) return false;
    file.precision(2);
    file << std::fixed;
    for (int i = 0; i < N; ++i) {
        for (int j = 0; j < N; ++j) {
            file << matrix[static_cast<size_t>(i) * N + j] << (j == N - 1 ? "" : " ");
        }
        file << "\n";
    }
    return true;
}

void run_mpi_task(int N, const std::string& csv_filename, int rank, int size) {
    std::string fileA = "A_" + std::to_string(N) + ".txt";
    std::string fileB = "B_" + std::to_string(N) + ".txt";
    std::string fileC = "C_" + std::to_string(N) + ".txt";

    std::vector<double> A, B, C;

    if (rank == 0) {
        std::ifstream checkA(fileA);
        if (!checkA.good()) {
            std::cout << "[N=" << N << "] Generating matrices...\n";
            if (!generator(fileA, N) || !generator(fileB, N)) {
                MPI_Abort(MPI_COMM_WORLD, 1);
            }
        }
        checkA.close();

        if (!readMatrix(fileA, A, N) || !readMatrix(fileB, B, N)) {
            std::cerr << "Error reading input files for N=" << N << "\n";
            MPI_Abort(MPI_COMM_WORLD, 1);
        }
        C.resize(static_cast<size_t>(N) * N, 0.0);
    } else {
        B.resize(static_cast<size_t>(N) * N);
    }

    std::vector<int> sendcounts(size);
    std::vector<int> displs(size);
    int base_rows = N / size;
    int remainder = N % size;
    int offset = 0;

    for (int i = 0; i < size; ++i) {
        int rows_for_proc = base_rows + (i < remainder ? 1 : 0);
        sendcounts[i] = rows_for_proc * N;
        displs[i] = offset;
        offset += sendcounts[i];
    }

    int local_rows = sendcounts[rank] / N;
    std::vector<double> local_A(sendcounts[rank]);
    std::vector<double> local_C(sendcounts[rank], 0.0);

    MPI_Barrier(MPI_COMM_WORLD);
    double start_time = MPI_Wtime();

    MPI_Bcast(B.data(), N * N, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    MPI_Scatterv(A.data(), sendcounts.data(), displs.data(), MPI_DOUBLE,
                 local_A.data(), sendcounts[rank], MPI_DOUBLE, 0, MPI_COMM_WORLD);

    for (int i = 0; i < local_rows; ++i) {
        for (int k = 0; k < N; ++k) {
            double r = local_A[static_cast<size_t>(i) * N + k];
            for (int j = 0; j < N; ++j) {
                local_C[static_cast<size_t>(i) * N + j] += r * B[static_cast<size_t>(k) * N + j];
            }
        }
    }

    MPI_Gatherv(local_C.data(), sendcounts[rank], MPI_DOUBLE,
                C.data(), sendcounts.data(), displs.data(), MPI_DOUBLE, 0, MPI_COMM_WORLD);

    double end_time = MPI_Wtime();
    double duration_ms = (end_time - start_time) * 1000.0;

    if (rank == 0) {
        writeMatrix(fileC, C, N);
        std::string cmd = "python3 verify.py " + std::to_string(N) + " " + fileA + " " + fileB + " " + fileC + " > /dev/null 2>&1";
        std::string verify_status = (std::system(cmd.c_str()) == 0) ? "OK" : "NO_PY_CHECK";

        double total_mem_mb = (static_cast<double>(sizeof(double)) * N * N * 3) / (1024.0 * 1024.0);

        bool file_exists = std::ifstream(csv_filename).good();
        std::ofstream csv(csv_filename, std::ios::app);
        if (!file_exists) {
            csv << "Processes;Size_N;Time_ms;Memory_MB;Verified\n";
        }
        csv << size << ";" << N << ";" << std::fixed << std::setprecision(3) << duration_ms << ";" 
            << std::setprecision(2) << total_mem_mb << ";" << verify_status << "\n";

        std::cout << "Processes: " << std::setw(2) << size
                  << " | N: " << std::setw(4) << N
                  << " | Time: " << std::fixed << std::setprecision(2) << std::setw(9) << duration_ms << " ms"
                  << " | Status: " << verify_status << "\n";
    }
}

int main(int argc, char* argv[]) {
    MPI_Init(&argc, &argv);

    int rank, size;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    if (argc >= 3) {
        int N = std::stoi(argv);
        std::string csv_file = argv;
        run_mpi_task(N, csv_file, rank, size);
    } else {
        std::vector<int> sizes = {200, 400, 800, 1200, 1600, 2000};
        for (int N : sizes) {
            run_mpi_task(N, "mpi_korolev_report.csv", rank, size);
        }
    }

    MPI_Finalize();
    return 0;
}
