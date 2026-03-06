/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#ifndef TIMEHISTORY_HPP
#define TIMEHISTORY_HPP

#include "DataStructures.hpp"

class TimeHistoryManager {
public:
    // Inicializar estrutura de armazenamento
    static void initializeTimeHistory(TimeHistoryData& history, const GlobalData& data);
    
    // Armazenar resposta em um passo de tempo
    static void storeResponse(TimeHistoryData& history, 
                             int step, 
                             double time,
                             const VectorXd& displacements,
                             const VectorXd& velocities,
                             const VectorXd& accelerations,
                             const GlobalData& data);
    
    // Armazenar forças nos isoladores
    static void storeIsolatorForces(TimeHistoryData& history,
                                   int step,
                                   const GlobalData& data);
    
    // Obter estatísticas
    static void printStatistics(const TimeHistoryData& history);
};

#endif // TIMEHISTORY_HPP
