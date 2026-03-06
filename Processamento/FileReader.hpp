/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#ifndef FILEREADER_HPP
#define FILEREADER_HPP

#include "DataStructures.hpp"
#include <fstream>
#include <sstream>
#include <iostream>

class FileReader {
public:
    // Leitura do arquivo de estrutura (portico_4x3.txt)
    static void readStructureFile(const string& filename, GlobalData& data);
    
    // Leitura do acelerograma (accel_ec8.txt)
    static void readAccelerogramFile(const string& filename, GlobalData& data);
    
    // Aplicar restrições dos isoladores: nós com isoladores nao sao restritos horizontalmente
    static void applyIsolatorFixities(GlobalData& data);
    
private:
    // Funções auxiliares
    static string trim(const string& str);
    static bool isComment(const string& line);
    static vector<string> split(const string& line);
};

#endif // FILEREADER_HPP
