#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <cstdlib>
#include <random>
#include <iomanip>
#include <cuda_runtime.h>

#define CUDA_CHECK(call) \
    do { \
        cudaError_t err = call; \
        if (err != cudaSuccess) { \
            std::cerr << "CUDA Error: " << cudaGetErrorString(err) \
                      << " at " << __FILE__ << ":" << __LINE__ << "\n"; \
            exit(1); \
        } \
    } while (0)

__global__ void matrixMulKernel(const double* A, const double* B, double* C, int N) {
    int row = blockIdx.y * blockDim.y + threadIdx.y;
    int col = blockIdx.x * blockDim.x + threadIdx.x;

    if (row < N && col < N) {
        double sum = 0.0;
        for (int k = 0; k < N; ++k) {
            sum += A[static_cast<size_t>(row) * N + k] * B[static_cast<size_t>(k) * N + col];
        }
        C[static_cast<size_t>(row) * N + col] = sum;
    }
}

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


double cpu_reference_time(const std::vector<double>& A, const std::vector<double>& B, int N) {
    std::vector<double> C_cpu(static_cast<size_t>(N) * N, 0.0);
    cudaEvent_t start, stop;
    CUDA_CHECK(cudaEventCreate(&start));
    CUDA_CHECK(cudaEventCreate(&stop));

    CUDA_CHECK(cudaEventRecord(start));
    for (int i = 0; i < N; ++i) {
        for (int k = 0; k < N; ++k) {
            double r = A[static_cast<size_t>(i) * N + k];
            for (int j = 0; j < N; ++j) {
                C_cpu[static_cast<size_t>(i) * N + j] += r * B[static_cast<size_t>(k) * N + j];
            }
        }
    }
    CUDA_CHECK(cudaEventRecord(stop));
    CUDA_CHECK(cudaEventSynchronize(stop));

    float ms = 0.0f;
    CUDA_CHECK(cudaEventElapsedTime(&ms, start, stop));
    CUDA_CHECK(cudaEventDestroy(start));
    CUDA_CHECK(cudaEventDestroy(stop));
    return static_cast<double>(ms);
}

void run_cuda_experiments() {
    cudaDeviceProp prop;
    CUDA_CHECK(cudaGetDeviceProperties(&prop, 0));
    std::cout << "Using GPU: " << prop.name << " (Max threads per block: " << prop.maxThreadsPerBlock << ")\n\n";

    std::vector<int> sizes = {200, 400, 800, 1200, 1600, 2000};
    std::vector<int> block_sizes = {8, 16, 32};

    std::ofstream csv("cuda_report.csv");
    csv << "Size_N;Block_Config;Threads_Per_Block;Grid_Config;Kernel_Time_ms;Total_Time_ms;CPU_Time_ms;Speedup_Kernel;Memory_MB;Verified\n";

    std::cout << std::setw(6) << "Size N" << " | "
              << std::setw(10) << "Block" << " | "
              << std::setw(12) << "Grid" << " | "
              << std::setw(13) << "GPU Time(ms)" << " | "
              << std::setw(10) << "Speedup" << " | "
              << std::setw(8) << "Check" << "\n";
    std::cout << std::string(72, '-') << "\n";

    for (int N : sizes) {
        std::string fileA = "A_" + std::to_string(N) + ".txt";
        std::string fileB = "B_" + std::to_string(N) + ".txt";
        std::string fileC = "C_" + std::to_string(N) + ".txt";

        std::ifstream checkA(fileA);
        if (!checkA.good()) {
            if (!generator(fileA, N) || !generator(fileB, N)) return;
        }
        checkA.close();

        std::vector<double> h_A, h_B;
        std::vector<double> h_C(static_cast<size_t>(N) * N, 0.0);
        if (!readMatrix(fileA, h_A, N) || !readMatrix(fileB, h_B, N)) return;

        double cpu_ms = cpu_reference_time(h_A, h_B, N);

        size_t bytes = static_cast<size_t>(N) * N * sizeof(double);
        double total_mem_mb = (bytes * 3.0) / (1024.0 * 1024.0);

        double *d_A, *d_B, *d_C;
        CUDA_CHECK(cudaMalloc(&d_A, bytes));
        CUDA_CHECK(cudaMalloc(&d_B, bytes));
        CUDA_CHECK(cudaMalloc(&d_C, bytes));

        cudaEvent_t start_total, stop_total, start_kernel, stop_kernel;
        CUDA_CHECK(cudaEventCreate(&start_total));
        CUDA_CHECK(cudaEventCreate(&stop_total));
        CUDA_CHECK(cudaEventCreate(&start_kernel));
        CUDA_CHECK(cudaEventCreate(&stop_kernel));

        for (int b_size : block_sizes) {
            dim3 threadsPerBlock(b_size, b_size);
            dim3 blocksPerGrid((N + b_size - 1) / b_size, (N + b_size - 1) / b_size);

            matrixMulKernel<<<blocksPerGrid, threadsPerBlock>>>(d_A, d_B, d_C, N);
            CUDA_CHECK(cudaDeviceSynchronize());

            CUDA_CHECK(cudaEventRecord(start_total));
            CUDA_CHECK(cudaMemcpy(d_A, h_A.data(), bytes, cudaMemcpyHostToDevice));
            CUDA_CHECK(cudaMemcpy(d_B, h_B.data(), bytes, cudaMemcpyHostToDevice));

            CUDA_CHECK(cudaEventRecord(start_kernel));
            matrixMulKernel<<<blocksPerGrid, threadsPerBlock>>>(d_A, d_B, d_C, N);
            CUDA_CHECK(cudaEventRecord(stop_kernel));

            CUDA_CHECK(cudaMemcpy(h_C.data(), d_C, bytes, cudaMemcpyDeviceToHost));
            CUDA_CHECK(cudaEventRecord(stop_total));
            CUDA_CHECK(cudaEventSynchronize(stop_total));

            float kernel_ms = 0.0f, total_ms = 0.0f;
            CUDA_CHECK(cudaEventElapsedTime(&kernel_ms, start_kernel, stop_kernel));
            CUDA_CHECK(cudaEventElapsedTime(&total_ms, start_total, stop_total));

            double speedup = cpu_ms / kernel_ms;

            writeMatrix(fileC, h_C, N);
            std::string python_path = "C:\\Users\\Pro\\AppData\\Local\\Programs\\Python\\Python313\\python.exe";
            std::string cmd = "\"" + python_path + "\" verify.py " + std::to_string(N) + " " + fileA + " " + fileB + " " + fileC + " > nul 2>&1";
            std::string verify_status = (std::system(cmd.c_str()) == 0) ? "OK" : "FAIL";

            std::string block_str = std::to_string(b_size) + "x" + std::to_string(b_size);
            std::string grid_str = std::to_string(blocksPerGrid.x) + "x" + std::to_string(blocksPerGrid.y);

            std::cout << std::setw(6) << N << " | "
                      << std::setw(10) << block_str << " | "
                      << std::setw(12) << grid_str << " | "
                      << std::setw(13) << std::fixed << std::setprecision(3) << kernel_ms << " | "
                      << std::setw(9) << std::fixed << std::setprecision(1) << speedup << "x | "
                      << std::setw(8) << verify_status << "\n";

            csv << N << ";" << block_str << ";" << (b_size * b_size) << ";" << grid_str << ";"
                << kernel_ms << ";" << total_ms << ";" << cpu_ms << ";" 
                << speedup << ";" << total_mem_mb << ";" << verify_status << "\n";
        }
        std::cout << std::string(72, '-') << "\n";

        CUDA_CHECK(cudaFree(d_A));
        CUDA_CHECK(cudaFree(d_B));
        CUDA_CHECK(cudaFree(d_C));
        CUDA_CHECK(cudaEventDestroy(start_total));
        CUDA_CHECK(cudaEventDestroy(stop_total));
        CUDA_CHECK(cudaEventDestroy(start_kernel));
        CUDA_CHECK(cudaEventDestroy(stop_kernel));
    }

    csv.close();
    std::string python_path = "C:\\Users\\Pro\\AppData\\Local\\Programs\\Python\\Python313\\python.exe";
    std::string excel_cmd = "\"" + python_path + "\" to_excel_cuda.py cuda_report.csv cuda_report.xlsx";
    std::system(excel_cmd.c_str());

    std::cout << "\nAll CUDA experiments finished! Results saved to 'cuda_report.csv'.\n";
}

int main() {
    run_cuda_experiments();
    return 0;
}
