/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#ifndef OUTPUTEXPORTER_HPP
#define OUTPUTEXPORTER_HPP

#include "DataStructures.hpp"
#include <string>

class OutputExporter {
public:
    // Exportar deslocamentos em formato texto (CSV-compatível)
    static void exportDisplacements(const string& filename, const TimeHistoryData& history);
    
    // Exportar velocidades
    static void exportVelocities(const string& filename, const TimeHistoryData& history);
    
    // Exportar acelerações
    static void exportAccelerations(const string& filename, const TimeHistoryData& history);
    
    // Exportar forças nos isoladores
    static void exportIsolatorForces(const string& filename, const TimeHistoryData& history);

    // Exportar mapa de GDLs por no
    static void exportDofMap(const string& filename, const GlobalData& data);

    // Exportar deslocamentos por no (Ux, Uy, Rz)
    static void exportNodeDisplacements(const string& filename, const TimeHistoryData& history, const GlobalData& data);

    // Exportar diagnostico de rigidez e acoplamentos de GDLs
    static void exportStiffnessDiagnostics(const string& filename, const GlobalData& data);
    
    // Exportar tudo em um arquivo único (formato matricial compacto)
    static void exportCompleteResults(const string& directory, const TimeHistoryData& history, const GlobalData& data);
    
    // Exportar em formato MATLAB (.mat) - opcional com bibliotecas externas
    // static void exportToMatlab(const string& filename, const TimeHistoryData& history);
};

#endif // OUTPUTEXPORTER_HPP
