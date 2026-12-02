#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <cstdlib>
#include <random>
#include <iomanip>
#include <omp.h>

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

double multiplication_process(const std::vector<double>& A, 
                              const std::vector<double>& B, 
                              std::vector<double>& C, 
                              int N, 
                              int num_threads) {
    std::fill(C.begin(), C.end(), 0.0);
    double start = omp_get_wtime();

    #pragma omp parallel for num_threads(num_threads) shared(A, B, C, N) schedule(static)
    for (int i = 0; i < N; ++i) {
        for (int k = 0; k < N; ++k) {
            double r = A[static_cast<size_t>(i) * N + k];
            for (int j = 0; j < N; ++j) {
                C[static_cast<size_t>(i) * N + j] += r * B[static_cast<size_t>(k) * N + j];
            }
        }
    }

    return (omp_get_wtime() - start) * 1000.0;
}

void test_single_size(int N, int active_cores, const std::string& csv_filename) {
    std::string fileA = "A_" + std::to_string(N) + ".txt";
    std::string fileB = "B_" + std::to_string(N) + ".txt";
    std::string fileC = "C_" + std::to_string(N) + ".txt";

    std::ifstream checkA(fileA);
    if (!checkA.good()) {
        std::cout << "[N=" << N << "] Generating matrices...\n";
        if (!generator(fileA, N) || !generator(fileB, N)) return;
    }
    checkA.close();

    std::vector<double> A, B;
    std::vector<double> C(static_cast<size_t>(N) * N, 0.0);
    if (!readMatrix(fileA, A, N) || !readMatrix(fileB, B, N)) return;

    bool file_exists = std::ifstream(csv_filename).good();
    std::ofstream csv(csv_filename, std::ios::app);
    if (!file_exists) {
        csv << "Active_Cores;Size_N;Threads;Time_ms;Speedup;Memory_MB;Verified\n";
    }

    double total_mem_mb = (static_cast<double>(sizeof(double)) * N * N * 3) / (1024.0 * 1024.0);
    std::vector<int> threads_list = {1, 2, 4, 8};
    double t1 = 0.0;

    for (int threads : threads_list) {
        double time_ms = multiplication_process(A, B, C, N, threads);
        if (threads == 1) t1 = time_ms;
        double speedup = t1 / time_ms;

        std::string verify_status = "SKIP";
        writeMatrix(fileC, C, N);
        std::string python_path = "C:\\Users\\Pro\\AppData\\Local\\Programs\\Python\\Python313\\python.exe";
        std::string cmd = "\"" + python_path + "\" verify.py " + std::to_string(N) + " " + fileA + " " + fileB + " " + fileC + " > nul 2>&1";
        verify_status = (std::system(cmd.c_str()) == 0) ? "OK" : "FAIL";

        std::cout << "Cores: " << active_cores << " | N: " << std::setw(4) << N 
                  << " | Threads: " << threads << " | Time: " << std::fixed << std::setprecision(2) << std::setw(8) << time_ms 
                  << " ms | Speedup: " << speedup << " | Check: " << verify_status << "\n";

        csv << active_cores << ";" << N << ";" << threads << ";" 
            << time_ms << ";" << speedup << ";" << total_mem_mb << ";" << verify_status << "\n";
    }
}

int main(int argc, char* argv[]) {
    if (argc >= 4) {
        int N = std::stoi(argv[1]);
        int cores = std::stoi(argv[2]);
        std::string csv_file = argv[3];
        test_single_size(N, cores, csv_file);
        return 0;
    }

    std::vector<int> all_sizes = {200, 400, 800, 1200, 1600, 2000};
    int max_cores = omp_get_max_threads();
    for (int N : all_sizes) {
        test_single_size(N, max_cores, "full_report.csv");
    }
    return 0;
}

