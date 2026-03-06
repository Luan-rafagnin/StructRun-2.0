/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#include "OutputExporter.hpp"
#include <fstream>
#include <iostream>
#include <iomanip>
#include <filesystem>

namespace fs = std::filesystem;

void OutputExporter::exportDisplacements(const string& filename, const TimeHistoryData& history) {
    ofstream file(filename);
    if (!file.is_open()) {
        cerr << "Erro: Não foi possível abrir arquivo de saída: " << filename << endl;
        return;
    }
    
    // Cabeçalho
    file << "Time[s]";
    for (int i = 0; i < history.n_gdl; i++) {
        file << ",GDL_" << i << "[m]";
    }
    file << "\n";
    
    // Dados
    for (int i = 0; i < history.n_steps; i++) {
        file << fixed << setprecision(6) << history.times[i];
        for (int j = 0; j < history.n_gdl; j++) {
            file << "," << scientific << setprecision(8) << history.displacements(i, j);
        }
        file << "\n";
    }
    
    file.close();
    cout << "Deslocamentos exportados: " << filename << endl;
}

// ============================================================================

void OutputExporter::exportVelocities(const string& filename, const TimeHistoryData& history) {
    ofstream file(filename);
    if (!file.is_open()) {
        cerr << "Erro: Não foi possível abrir arquivo de saída: " << filename << endl;
        return;
    }
    
    // Cabeçalho
    file << "Time[s]";
    for (int i = 0; i < history.n_gdl; i++) {
        file << ",GDL_" << i << "[m/s]";
    }
    file << "\n";
    
    // Dados
    for (int i = 0; i < history.n_steps; i++) {
        file << fixed << setprecision(6) << history.times[i];
        for (int j = 0; j < history.n_gdl; j++) {
            file << "," << scientific << setprecision(8) << history.velocities(i, j);
        }
        file << "\n";
    }
    
    file.close();
    cout << "Velocidades exportadas: " << filename << endl;
}

// ============================================================================

void OutputExporter::exportAccelerations(const string& filename, const TimeHistoryData& history) {
    ofstream file(filename);
    if (!file.is_open()) {
        cerr << "Erro: Não foi possível abrir arquivo de saída: " << filename << endl;
        return;
    }
    
    // Cabeçalho
    file << "Time[s]";
    for (int i = 0; i < history.n_gdl; i++) {
        file << ",GDL_" << i << "[m/s2]";
    }
    file << "\n";
    
    // Dados
    for (int i = 0; i < history.n_steps; i++) {
        file << fixed << setprecision(6) << history.times[i];
        for (int j = 0; j < history.n_gdl; j++) {
            file << "," << scientific << setprecision(8) << history.accelerations(i, j);
        }
        file << "\n";
    }
    
    file.close();
    cout << "Acelerações exportadas: " << filename << endl;
}

// ============================================================================

void OutputExporter::exportIsolatorForces(const string& filename, const TimeHistoryData& history) {
    ofstream file(filename);
    if (!file.is_open()) {
        cerr << "Erro: Não foi possível abrir arquivo de saída: " << filename << endl;
        return;
    }
    
    // Cabeçalho
    file << "Time[s]";
    for (int i = 0; i < history.n_isolators; i++) {
        file << ",Isolator_" << i << "[kN]";
    }
    file << "\n";
    
    // Dados
    for (int i = 0; i < history.n_steps; i++) {
        file << fixed << setprecision(6) << history.times[i];
        for (int j = 0; j < history.n_isolators; j++) {
            file << "," << scientific << setprecision(8) << history.isolator_forces(i, j);
        }
        file << "\n";
    }
    
    file.close();
    cout << "Forças dos isoladores exportadas: " << filename << endl;
}

// ============================================================================

void OutputExporter::exportCompleteResults(const string& directory, const TimeHistoryData& history, const GlobalData& data) {
    // Criar diretório se não existir
    if (!fs::exists(directory)) {
        try {
            fs::create_directories(directory);
            cout << "Diretório criado: " << directory << endl;
        } catch (const fs::filesystem_error& e) {
            cerr << "Erro ao criar diretório: " << e.what() << endl;
            return;
        }
    }
    
    // Exportar cada arquivo
    string path_disp = directory + "/displacements.txt";
    string path_velo = directory + "/velocities.txt";
    string path_acce = directory + "/accelerations.txt";
    string path_isol = directory + "/isolator_forces.txt";
    
    exportDisplacements(path_disp, history);
    exportVelocities(path_velo, history);
    exportAccelerations(path_acce, history);
    if (history.n_isolators > 0) {
        exportIsolatorForces(path_isol, history);
    }
    
    cout << "\nTodos os resultados exportados para: " << directory << endl;
}
