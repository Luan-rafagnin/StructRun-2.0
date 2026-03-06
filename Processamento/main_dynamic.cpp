/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#include <iostream>
#include <string>
#include "DataStructures.hpp"
#include "FileReader.hpp"
#include "StiffnessMatrix.hpp"
#include "NewmarkSolver.hpp"
#include "OutputExporter.hpp"
#include "TimeHistory.hpp"

using namespace std;

void printWelcome() {
    cout << "\n" << string(60, '=') << endl;
    cout << "StructRun - Análise Dinâmica Não-Linear com Isoladores Sísmicos" << endl;
    cout << "Time-History Analysis (Newmark-Beta)" << endl;
    cout << string(60, '=') << "\n" << endl;
}

void printUsage(const string& program_name) {
    cout << "Uso: " << program_name << " <arquivo_estrutura> <arquivo_acelerograma> [saida_dir]\n" << endl;
    cout << "Exemplo:" << endl;
    cout << "  " << program_name << " InputStructures/portico_4x3.txt InputStructures/accel_ec8.txt OutputStructures\n" << endl;
}

int main(int argc, char* argv[]) {
    printWelcome();
    
    // ===== VERIFICAR ARGUMENTOS =====
    if (argc < 3) {
        cerr << "Erro: Argumentos insuficientes!\n" << endl;
        printUsage(argv[0]);
        return 1;
    }
    
    string file_structure = argv[1];
    string file_accel = argv[2];
    string output_dir = (argc > 3) ? argv[3] : "OutputStructures";
    
    cout << "Arquivo de estrutura: " << file_structure << endl;
    cout << "Arquivo de acelerograma: " << file_accel << endl;
    cout << "Diretório de saída: " << output_dir << "\n" << endl;
    
    try {
        // ===== INICIALIZAR DADOS GLOBAIS =====
        GlobalData data;
        
        // ===== LEITURA DE ARQUIVOS DE ENTRADA =====
        cout << ">>> LENDO ARQUIVOS DE ENTRADA...\n" << endl;
        FileReader::readStructureFile(file_structure, data);
        FileReader::readAccelerogramFile(file_accel, data);
        
        // ===== APLICAR RESTRIÇÕES DOS ISOLADORES =====
        FileReader::applyIsolatorFixities(data);
        
        // ===== CONFIGURAÇÃO DE GRAUS DE LIBERDADE =====
        cout << "\n>>> CONFIGURANDO SISTEMA...\n" << endl;
        StiffnessMatrixBuilder::setupDOFs(data);
        
        // ===== MONTAGEM DE MATRIZES =====
        cout << "\n>>> MONTANDO MATRIZES GLOBAIS...\n" << endl;
        StiffnessMatrixBuilder::assembleMassMatrix(data);
        StiffnessMatrixBuilder::assembleStiffnessMatrix(data);
        
        // Amortecimento de Rayleigh (assumir 5% de amortecimento crítico em 2 frequências)
        // Para simplificar, usar f1=0.5 Hz e f2=2.0 Hz com 5% amortecimento
        double freq1 = 0.5;
        double freq2 = 2.0;
        double damp_ratio = 0.05;
        StiffnessMatrixBuilder::assembleRayleighDamping(data, freq1, freq2, damp_ratio, damp_ratio);
        
        // ===== VERIFICAÇÃO DE ENTRADA =====
        cout << "\nVerificação dos dados:" << endl;
        cout << "  Nós: " << data.nodes.size() << endl;
        cout << "  Elementos: " << data.elements.size() << endl;
        cout << "  Isoladores: " << data.isolators.size() << endl;
        cout << "  GDLs livres: " << data.n_gdl << endl;
        cout << "  Passos temporais: " << data.n_steps << endl;
        cout << "  Duração total: " << data.time_series.back() << " s\n" << endl;
        
        // ===== ANÁLISE DINÂMICA (NEWMARK-BETA) =====
        cout << ">>> EXECUTANDO ANÁLISE DINÂMICA...\n" << endl;
        TimeHistoryData history;
        NewmarkSolver::solveTimeHistory(data, history);
        
        // ===== EXPORTAÇÃO DE RESULTADOS =====
        cout << ">>> EXPORTANDO RESULTADOS...\n" << endl;
        OutputExporter::exportCompleteResults(output_dir, history, data);
        
        cout << "\n" << string(60, '=') << endl;
        cout << "ANÁLISE CONCLUÍDA COM SUCESSO!" << endl;
        cout << string(60, '=') << "\n" << endl;
        
        return 0;
        
    } catch (const exception& e) {
        cerr << "\nERRO DURANTE A EXECUÇÃO: " << e.what() << endl;
        return 1;
    }
}
