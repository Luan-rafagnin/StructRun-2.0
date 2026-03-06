/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#ifndef ISOLATORS_HPP
#define ISOLATORS_HPP

#include "DataStructures.hpp"
#include <cmath>

class IsolatorManager {
public:
    // Atualizar rigidez tangente e força do isolador para deslocamento atual
    static void updateIsolatorForce(BilinearIsolator& isolator, double displacement);
    
    // Calcular força restauradora (histerética) baseado na curva bilinear
    static double computeRestoringForce(const BilinearIsolator& isolator, double u);
    
    // Obter rigidez tangente atual
    static double getTangentStiffness(const BilinearIsolator& isolator, double u);
    
    // Resetar histórico do isolador
    static void resetIsolator(BilinearIsolator& isolator);
    
    // Calcular energia dissipada (área do ciclo de histerese)
    static double computeHysteresisEnergy(const BilinearIsolator& isolator);
    
private:
    // Auxiliares para o modelo bilinear
    static double getYieldDisplacement(const BilinearIsolator& isolator);
};

#endif // ISOLATORS_HPP
