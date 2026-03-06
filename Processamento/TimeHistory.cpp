/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#include "TimeHistory.hpp"
#include <iostream>
#include <cmath>
#include <algorithm>

void TimeHistoryManager::initializeTimeHistory(TimeHistoryData& history, const GlobalData& data) {
    history.initialize(data.n_steps, data.n_gdl, data.isolators.size());
    
    // Copiar tempos
    for (int i = 0; i < data.n_steps; i++) {
        history.times[i] = data.time_series[i];
    }
    
    cout << "TimeHistory inicializado: " << data.n_steps << " passos, " 
         << data.n_gdl << " GDLs, " << data.isolators.size() << " isoladores" << endl;
}

// ============================================================================

void TimeHistoryManager::storeResponse(TimeHistoryData& history,
                                      int step,
                                      double time,
                                      const VectorXd& displacements,
                                      const VectorXd& velocities,
                                      const VectorXd& accelerations,
                                      const GlobalData& data) {
    if (step >= 0 && step < history.n_steps) {
        history.times[step] = time;
        
        for (int i = 0; i < history.n_gdl && i < displacements.size(); i++) {
            history.displacements(step, i) = displacements(i);
            history.velocities(step, i) = velocities(i);
            history.accelerations(step, i) = accelerations(i);
        }
    }
}

// ============================================================================

void TimeHistoryManager::storeIsolatorForces(TimeHistoryData& history,
                                            int step,
                                            const GlobalData& data) {
    if (step >= 0 && step < history.n_steps) {
        for (int i = 0; i < history.n_isolators && i < data.isolators.size(); i++) {
            history.isolator_forces(step, i) = data.isolators[i].F_current;
        }
    }
}

// ============================================================================

void TimeHistoryManager::printStatistics(const TimeHistoryData& history) {
    cout << "\n========================================" << endl;
    cout << "ESTATÍSTICAS DA RESPOSTA TEMPORAL" << endl;
    cout << "========================================" << endl;
    
    cout << "\nDeslocamentos:" << endl;
    for (int i = 0; i < history.n_gdl; i++) {
        double u_max = history.displacements.col(i).maxCoeff();
        double u_min = history.displacements.col(i).minCoeff();
        double u_rms = sqrt((history.displacements.col(i).array().pow(2)).sum() / history.n_steps);
        
        cout << "  GDL " << i << ": Max = " << u_max << " m, Min = " << u_min 
             << " m, RMS = " << u_rms << " m" << endl;
    }
    
    cout << "\nVelocidades:" << endl;
    for (int i = 0; i < min(3, history.n_gdl); i++) {
        double v_max = history.velocities.col(i).maxCoeff();
        double v_min = history.velocities.col(i).minCoeff();
        
        cout << "  GDL " << i << ": Max = " << v_max << " m/s, Min = " << v_min << " m/s" << endl;
    }
    
    if (history.n_isolators > 0) {
        cout << "\nForças nos Isoladores:" << endl;
        for (int i = 0; i < min(3, history.n_isolators); i++) {
            double F_max = history.isolator_forces.col(i).maxCoeff();
            double F_min = history.isolator_forces.col(i).minCoeff();
            
            cout << "  Isolador " << i << ": Max = " << F_max << " kN, Min = " << F_min << " kN" << endl;
        }
    }
    
    cout << "\n========================================\n" << endl;
}
