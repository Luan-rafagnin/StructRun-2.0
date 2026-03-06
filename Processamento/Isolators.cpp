/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#include "Isolators.hpp"

double IsolatorManager::getYieldDisplacement(const BilinearIsolator& isolator) {
    return isolator.Fy / isolator.k1;
}

// ============================================================================

void IsolatorManager::updateIsolatorForce(BilinearIsolator& isolator, double displacement) {
    isolator.u_previous = isolator.u_current;
    isolator.u_current = displacement;
    
    // Força tentativa (elástica)
    double F_trial = isolator.k1 * displacement;
    
    // Verificar se cedeu
    if (abs(F_trial) > isolator.Fy) {
        // Está em regime plástico (endurecimento)
        isolator.k_tangent = isolator.k2;
        
        double u_y = getYieldDisplacement(isolator);
        if (displacement >= 0) {
            isolator.F_current = isolator.Fy + isolator.k2 * (displacement - u_y);
        } else {
            isolator.F_current = -isolator.Fy + isolator.k2 * (displacement + u_y);
        }
    } else {
        // Regime elástico
        isolator.k_tangent = isolator.k1;
        isolator.F_current = isolator.k1 * displacement;
    }
    
    isolator.F_previous = isolator.F_current;
}

// ============================================================================

double IsolatorManager::computeRestoringForce(const BilinearIsolator& isolator, double u) {
    double F_trial = isolator.k1 * u;
    
    if (abs(F_trial) > isolator.Fy) {
        double u_y = getYieldDisplacement(isolator);
        if (u >= 0) {
            return isolator.Fy + isolator.k2 * (u - u_y);
        } else {
            return -isolator.Fy + isolator.k2 * (u + u_y);
        }
    } else {
        return isolator.k1 * u;
    }
}

// ============================================================================

double IsolatorManager::getTangentStiffness(const BilinearIsolator& isolator, double u) {
    double F_trial = isolator.k1 * u;
    
    if (abs(F_trial) > isolator.Fy) {
        return isolator.k2;
    } else {
        return isolator.k1;
    }
}

// ============================================================================

void IsolatorManager::resetIsolator(BilinearIsolator& isolator) {
    isolator.u_current = 0.0;
    isolator.u_previous = 0.0;
    isolator.F_current = 0.0;
    isolator.F_previous = 0.0;
    isolator.k_tangent = isolator.k1;
    isolator.history.clear();
}

// ============================================================================

double IsolatorManager::computeHysteresisEnergy(const BilinearIsolator& isolator) {
    // Implementação simplificada: área aproximada do ciclo
    // Fórmula: E_D = 4 * Fy * (D_max - D_y)
    // onde D_max é o deslocamento máximo registrado
    
    double D_max = 0.0;
    for (const auto& point : isolator.history) {
        if (abs(point.first) > D_max) {
            D_max = abs(point.first);
        }
    }
    
    double u_y = getYieldDisplacement(isolator);
    if (D_max > u_y) {
        return 4.0 * isolator.Fy * (D_max - u_y);
    }
    return 0.0;
}
