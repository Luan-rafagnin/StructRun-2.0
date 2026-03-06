cmake_minimum_required(VERSION 3.20)
project(StructRun)

set(CMAKE_CXX_STANDARD 17)

# ===== USAR FetchContent PARA BAIXAR EIGEN =====
include(FetchContent)

FetchContent_Declare(
    Eigen
    URL https://gitlab.com/libeigen/eigen/-/archive/3.4.0/eigen-3.4.0.zip
)

FetchContent_GetProperties(Eigen)
if(NOT Eigen_POPULATED)
    FetchContent_Populate(Eigen)
    set(CMAKE_MODULE_PATH ${CMAKE_MODULE_PATH} "${eigen_SOURCE_DIR}/cmake")
endif()

# ===== EXECUTÁVEIS =====

# Executável original (análise estática)
add_executable(StructRun main.cpp r8lib.hpp r8lib.cpp)

# Executável para análise dinâmica com isoladores (NOVO)
add_executable(StructRunDynamic 
    main_dynamic.cpp
    DataStructures.hpp
    FileReader.hpp
    FileReader.cpp
    Isolators.hpp
    Isolators.cpp
    StiffnessMatrix.hpp
    StiffnessMatrix.cpp
    TimeHistory.hpp
    TimeHistory.cpp
    NewmarkSolver.hpp
    NewmarkSolver.cpp
    OutputExporter.hpp
    OutputExporter.cpp
)

# Incluir diretório Eigen
target_include_directories(StructRunDynamic PRIVATE ${eigen_SOURCE_DIR})
