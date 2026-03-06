/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#include "NewmarkSolver.hpp"
#include "TimeHistory.hpp"
#include <iostream>
#include <cmath>
#include <Eigen/LU>
#include <Eigen/SVD>

#ifndef M_PI
#define M_PI 3.141592653589793
#endif

void NewmarkSolver::solveTimeHistory(GlobalData& data, TimeHistoryData& history) {
    cout << "\n========================================" << endl;
    cout << "INICIANDO ANÁLISE DINÂMICA (NEWMARK-BETA)" << endl;
    cout << "========================================\n" << endl;
    
    cout << "Parâmetros: gamma = " << data.gamma_newmark 
         << ", beta = " << data.beta_newmark << endl;
    cout << "Passo de tempo: " << data.dt << " s" << endl;
    cout << "Total de passos: " << data.n_steps << endl;
    cout << "Tolerância convergência: " << data.tolerance << endl << endl;
    
    double dt = data.dt;
    double gamma = data.gamma_newmark;
    double beta = data.beta_newmark;
    
    // Inicializar resposta
    VectorXd u = VectorXd::Zero(data.n_gdl);
    VectorXd v = VectorXd::Zero(data.n_gdl);
    VectorXd a = VectorXd::Zero(data.n_gdl);
    
    // Armazenar resposta inicial
    TimeHistoryManager::initializeTimeHistory(history, data);
    TimeHistoryManager::storeResponse(history, 0, data.time_series[0], u, v, a, data);
    TimeHistoryManager::storeIsolatorForces(history, 0, data);
    
    // Vetores de participação: excitação em X e Y
    VectorXd participation_x = VectorXd::Zero(data.n_gdl);
    VectorXd participation_y = VectorXd::Zero(data.n_gdl);
    for (const auto& [node_id, gdls] : data.gdl_map) {
        if (gdls.size() > 0 && gdls[0] >= 0) {
            participation_x(gdls[0]) = 1.0;
        }
        if (gdls.size() > 1 && gdls[1] >= 0) {
            participation_y(gdls[1]) = 1.0;
        }
    }

    // ===== LOOP TEMPORAL =====
    for (int step = 0; step < data.n_steps - 1; step++) {
        double t_current = data.time_series[step];
        double t_next = data.time_series[step + 1];
        double a_base_x = data.accel_series[step] * data.excitation_scale_x;  // Aceleracao da base em X [m/s²]
        double a_base_y = 0.0;
        if (step < static_cast<int>(data.accel_series_y.size())) {
            a_base_y = data.accel_series_y[step] * data.excitation_scale_y;
        }
        
        if ((step + 1) % 100 == 0) {
            cout << "Passo temporal: " << (step + 1) << " / " << data.n_steps 
                 << "  (t = " << t_current << " s)" << endl;
        }
        
        // Vetor forçado (aceleração sísmica aplicada como força equivalente)
        // F_ext = -M * (a_x * Gamma_x + a_y * Gamma_y)
        VectorXd F_ext = -data.M * (a_base_x * participation_x + a_base_y * participation_y);
        
        // ===== PREDIÇÃO (Newmark) =====
        VectorXd u_pred(data.n_gdl);
        VectorXd v_pred(data.n_gdl);
        VectorXd a_pred(data.n_gdl);
        
        predictDisplacements(u, v, a, u_pred, v_pred, a_pred, dt, beta);
        
        // ===== ITERAÇÃO NEWTON-RAPHSON =====
        VectorXd u_new = u_pred;
        VectorXd v_new = v_pred;
        VectorXd a_new = a_pred;
        
        int iterations = 0;
        bool converged = newtonRaphsonIteration(data, u_new, v_new, a_new,
                                               u_pred, v_pred, a_pred,
                                               F_ext, dt, iterations);
        
        if (!converged && (step + 1) % 200 == 0) {
            cout << "  AVISO: Não convergiu no passo " << (step + 1) 
                 << " (iterações: " << iterations << ")" << endl;
        }
        
        // ===== ATUALIZAR ESTADO =====
        u = u_new;
        v = v_new;
        a = a_new;
        
        // ===== ARMAZENAR RESPOSTA =====
        TimeHistoryManager::storeResponse(history, step + 1, t_next, u, v, a, data);
        TimeHistoryManager::storeIsolatorForces(history, step + 1, data);
    }
    
    cout << "\nAnálise concluída com sucesso!" << endl;
    cout << "========================================\n" << endl;
    
    // Estatísticas
    TimeHistoryManager::printStatistics(history);
}

// ============================================================================

void NewmarkSolver::predictDisplacements(const VectorXd& u_n, const VectorXd& v_n, const VectorXd& a_n,
                                        VectorXd& u_pred, VectorXd& v_pred, VectorXd& a_pred,
                                        double dt, double beta) {
    // Predição padrão do método Newmark
    double gamma = 0.5;  // valor padrão usado para predição

    u_pred = u_n + v_n * dt + (0.5 - beta) * dt * dt * a_n;
    v_pred = v_n + (1.0 - gamma) * dt * a_n;
    a_pred = a_n;
}

// ============================================================================

bool NewmarkSolver::newtonRaphsonIteration(GlobalData& data,
                                          VectorXd& u,
                                          VectorXd& v,
                                          VectorXd& a,
                                          const VectorXd& u_pred,
                                          const VectorXd& v_pred,
                                          const VectorXd& a_pred,
                                          const VectorXd& F_ext,
                                          double dt,
                                          int& iterations) {
    double gamma = data.gamma_newmark;
    double beta = data.beta_newmark;

    // Coeficientes do Newmark
    double a0 = 1.0 / (beta * dt * dt);
    double a1 = gamma / (beta * dt);
    double a2 = 1.0 / (beta * dt);
    double a3 = 1.0 / (2.0 * beta) - 1.0;

    // Estado inicial começa na predição
    u = u_pred;
    v = v_pred;
    a = a_pred;

    for (iterations = 0; iterations < data.max_iterations; iterations++) {
        // ===== Atualizar rigidez tangente dos isoladores =====
        for (auto& isolator : data.isolators) {
            int node_id = isolator.node_base;
            const auto& gdls = data.gdl_map.at(node_id);

            int dof_global = -1;
            if (isolator.dof_direction == 0) {
                dof_global = gdls[0];  // X
            } else if (isolator.dof_direction == 1) {
                dof_global = gdls[1];  // Y
            }

            if (dof_global >= 0) {
                double u_iso = u(dof_global);
                IsolatorManager::updateIsolatorForce(isolator, u_iso);
            }
        }

        // ===== Montar rigidez efetiva =====
        StiffnessMatrixBuilder::updateTangentStiffnessMatrix(data);
        MatrixXd K_eff = data.K_tangent + a1 * data.C + a0 * data.M;

        // ===== Resíduo dinâmico =====
        VectorXd F_int = computeRestoringForces(data, u);
        VectorXd R = F_ext - (F_int + data.C * v + data.M * a);

        // ===== Resolver incremento =====
        VectorXd delta_u = K_eff.fullPivLu().solve(R);

        // ===== Atualizar estados =====
        u = u + delta_u;
        // Aceleração relativa do passo: Δu / (β·dt²)
        a = a0 * (u - u_pred);
        v = v_pred + gamma * dt * a;

        // ===== Critério de convergência =====
        if (delta_u.norm() < data.tolerance) {
            return true;
        }
    }

    return false;
}

// ============================================================================

MatrixXd NewmarkSolver::getEffectiveStiffnessMatrix(const GlobalData& data, double dt) {
    double gamma = data.gamma_newmark;
    double beta = data.beta_newmark;
    
    double c0 = 1.0 / (beta * dt * dt);
    double c1 = gamma / (beta * dt);
    
    MatrixXd K_eff = data.K_tangent + (c1 * data.C) + (c0 * data.M);
    return K_eff;
}

// ============================================================================

VectorXd NewmarkSolver::computeRestoringForces(const GlobalData& data, const VectorXd& u) {
    VectorXd F_restore = VectorXd::Zero(data.n_gdl);
    
    // Forças lineares da estrutura
    F_restore = data.K * u;
    
    // Forças não-lineares dos isoladores (sobrescrevem nos nós da base)
    for (const auto& isolator : data.isolators) {
        int node_id = isolator.node_base;
        const auto& gdls = data.gdl_map.at(node_id);
        
        int dof_global = -1;
        if (isolator.dof_direction == 0) {
            dof_global = gdls[0];  // X
        } else if (isolator.dof_direction == 1) {
            dof_global = gdls[1];  // Y
        }
        
        if (dof_global >= 0) {
            double u_iso = u(dof_global);
            F_restore(dof_global) = IsolatorManager::computeRestoringForce(isolator, u_iso);
        }
    }
    
    return F_restore;
}

// ============================================================================

double NewmarkSolver::computeResidual(const GlobalData& data,
                                      const VectorXd& u, const VectorXd& v, const VectorXd& a,
                                      const VectorXd& F_ext) {
    VectorXd F_inertia = data.M * a;
    VectorXd F_damping = data.C * v;
    VectorXd F_restore = computeRestoringForces(data, u);
    
    VectorXd residual = F_ext - (F_inertia + F_damping + F_restore);
    return residual.norm();
}
