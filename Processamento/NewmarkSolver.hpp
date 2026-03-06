/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#ifndef NEWMARKSOLVER_HPP
#define NEWMARKSOLVER_HPP

#include "DataStructures.hpp"
#include "Isolators.hpp"
#include "StiffnessMatrix.hpp"

class NewmarkSolver {
public:
    // Resolver análise dinâmica passo-a-passo
    static void solveTimeHistory(GlobalData& data, TimeHistoryData& history);
    
    // Algoritmo de Newton-Raphson modificado para não-linearidade
    static bool newtonRaphsonIteration(GlobalData& data,
                                      VectorXd& u,
                                      VectorXd& v,
                                      VectorXd& a,
                                      const VectorXd& u_pred,
                                      const VectorXd& v_pred,
                                      const VectorXd& a_pred,
                                      const VectorXd& F_ext,
                                      double dt,
                                      int& iterations);
    
    // Calcular amplitude dinâmica de Newmark
    static Eigen::MatrixXd getEffectiveStiffnessMatrix(const GlobalData& data, double dt);
    
    // Calcular força restauradora não-linear
    static VectorXd computeRestoringForces(const GlobalData& data, const VectorXd& u);
    
private:
    // Predição inicial para o passo
    static void predictDisplacements(const VectorXd& u_n, const VectorXd& v_n, const VectorXd& a_n,
                                    VectorXd& u_pred, VectorXd& v_pred, VectorXd& a_pred,
                                    double dt, double beta);
    
    // Correção iterativa
    static VectorXd solveLinearSystem(const MatrixXd& K_eff, const VectorXd& rhs);
    
    // Calcular resíduo (forças desequilibradas)
    static double computeResidual(const GlobalData& data,
                                  const VectorXd& u, const VectorXd& v, const VectorXd& a,
                                  const VectorXd& F_ext);
};

#endif // NEWMARKSOLVER_HPP
