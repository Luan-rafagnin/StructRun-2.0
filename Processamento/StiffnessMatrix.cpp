/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#include "StiffnessMatrix.hpp"
#include <iostream>
#include <cmath>
#include <algorithm>

#ifndef M_PI
#define M_PI 3.141592653589793
#endif

void StiffnessMatrixBuilder::setupDOFs(GlobalData& data) {
    cout << "Configurando graus de liberdade..." << endl;
    
    int gdl_counter = 0;
    
    for (auto& node : data.nodes) {
        vector<int> node_gdls(3, -1);  // {gdl_x, gdl_y, gdl_z}
        
        // X
        if (node.fixity_x == 0) {
            node_gdls[0] = gdl_counter++;
        }
        
        // Y
        if (node.fixity_y == 0) {
            node_gdls[1] = gdl_counter++;
        }
        
        // Z (rotação ou deslocamento Z)
        if (node.fixity_z == 0) {
            node_gdls[2] = gdl_counter++;
        }
        
        data.gdl_map[node.id] = node_gdls;
    }
    
    data.n_gdl = gdl_counter;
    cout << "Total de GDLs livres: " << data.n_gdl << endl;
}

// ============================================================================

void StiffnessMatrixBuilder::assembleMassMatrix(GlobalData& data) {
    cout << "Montando matriz de massa..." << endl;
    
    data.M.setZero(data.n_gdl, data.n_gdl);
    
    for (const auto& node : data.nodes) {
        // Massa nodal (equivalente em X, Y)
        double mass = node.mass;
        
        if (mass > 0) {
            const auto& gdls = data.gdl_map.at(node.id);
            
            if (gdls[0] >= 0) {  // GDL em X
                data.M(gdls[0], gdls[0]) += mass;
            }
            
            if (gdls[1] >= 0) {  // GDL em Y
                data.M(gdls[1], gdls[1]) += mass;
            }
            
            // Para rotação (Z), usar momento de inércia (simplificado)
            // I_z ≈ (1/12) * m * (L^2)  (assumir comprimento característico)
            if (gdls[2] >= 0 && node.mass > 0) {
                double I_z = (node.mass / 12.0) * 1.0;  // L = 1.0 como padrão
                data.M(gdls[2], gdls[2]) += I_z;
            }
        }
    }
}

// ============================================================================

MatrixXd StiffnessMatrixBuilder::assembleLocalStiffnessBeam2D(const Element& elem,
                                                              const Material& material,
                                                              const Section& section) {
    // Matriz de rigidez local para viga 2D (6 x 6)
    // GDLs: [ux_i, uy_i, rz_i, ux_j, uy_j, rz_j]
    
    double EA = material.E * section.A;
    double EI = material.E * section.Iz;
    double L = elem.length;
    
    MatrixXd k_local(6, 6);
    k_local.setZero();
    
    // Componentes axiais (EA/L)
    double k_axial = EA / L;
    k_local(0, 0) = k_axial;
    k_local(0, 3) = -k_axial;
    k_local(3, 0) = -k_axial;
    k_local(3, 3) = k_axial;
    
    // Componentes de flexão (4EI/L, 6EI/L², etc.)
    double k_flex_12 = 12.0 * EI / (L * L * L);
    double k_flex_6 = 6.0 * EI / (L * L);
    double k_flex_4 = 4.0 * EI / L;
    double k_flex_2 = 2.0 * EI / L;
    
    // Linha/Coluna 1 (uy_i)
    k_local(1, 1) = k_flex_12;
    k_local(1, 2) = k_flex_6;
    k_local(1, 4) = -k_flex_12;
    k_local(1, 5) = k_flex_6;
    
    // Linha/Coluna 2 (rz_i)
    k_local(2, 1) = k_flex_6;
    k_local(2, 2) = k_flex_4;
    k_local(2, 4) = -k_flex_6;
    k_local(2, 5) = k_flex_2;
    
    // Linha/Coluna 4 (uy_j)
    k_local(4, 1) = -k_flex_12;
    k_local(4, 2) = -k_flex_6;
    k_local(4, 4) = k_flex_12;
    k_local(4, 5) = -k_flex_6;
    
    // Linha/Coluna 5 (rz_j)
    k_local(5, 1) = k_flex_6;
    k_local(5, 2) = k_flex_2;
    k_local(5, 4) = -k_flex_6;
    k_local(5, 5) = k_flex_4;
    
    return k_local;
}

// ============================================================================

MatrixXd StiffnessMatrixBuilder::getTransformationMatrix(double L, double dx, double dy) {
    // Matriz de transformação 6x6 para viga 2D
    // Rotação no plano XY
    
    MatrixXd T(6, 6);
    T.setZero();
    
    double cx = dx / L;  // cos(theta)
    double cy = dy / L;  // sin(theta)
    
    // Bloco superior esquerdo (nó i)
    T(0, 0) = cx;   T(0, 1) = cy;
    T(1, 0) = -cy;  T(1, 1) = cx;
    T(2, 2) = 1.0;
    
    // Bloco inferior direito (nó j)
    T(3, 3) = cx;   T(3, 4) = cy;
    T(4, 3) = -cy;  T(4, 4) = cx;
    T(5, 5) = 1.0;
    
    return T;
}

// ============================================================================

void StiffnessMatrixBuilder::assembleStiffnessMatrix(GlobalData& data) {
    cout << "Montando matriz de rigidez linear (método de rigidez direta)..." << endl;
    
    data.K.setZero(data.n_gdl, data.n_gdl);
    data.K_tangent.setZero(data.n_gdl, data.n_gdl);
    
    for (const auto& elem : data.elements) {
        // Encontrar material e seção
        Material mat;
        Section sec;
        
        for (const auto& m : data.materials) {
            if (m.id == elem.material_id) {
                mat = m;
                break;
            }
        }
        
        for (const auto& s : data.sections) {
            if (s.id == elem.section_id) {
                sec = s;
                break;
            }
        }
        
        // Montar matriz local
        MatrixXd k_local = assembleLocalStiffnessBeam2D(elem, mat, sec);
        
        // Transformação de coordenadas (se necessário)
        // Para simplificar, assumir elementos alinhados com eixos
        
        // Mapear GDLs globais
        vector<int> global_gdls;
        
        // Nó i
        const auto& gdl_i = data.gdl_map.at(elem.node_i);
        global_gdls.push_back(gdl_i[0]);  // ux
        global_gdls.push_back(gdl_i[1]);  // uy
        global_gdls.push_back(gdl_i[2]);  // rz
        
        // Nó j
        const auto& gdl_j = data.gdl_map.at(elem.node_j);
        global_gdls.push_back(gdl_j[0]);  // ux
        global_gdls.push_back(gdl_j[1]);  // uy
        global_gdls.push_back(gdl_j[2]);  // rz
        
        // Assemblagem global (ignorar GDLs fixos)
        for (int local_i = 0; local_i < 6; local_i++) {
            int global_i = global_gdls[local_i];
            if (global_i < 0) continue;
            
            for (int local_j = 0; local_j < 6; local_j++) {
                int global_j = global_gdls[local_j];
                if (global_j < 0) continue;
                
                data.K(global_i, global_j) += k_local(local_i, local_j);
            }
        }
    }
    
    data.K_tangent = data.K;  // Inicializar com K linear
}

// ============================================================================

void StiffnessMatrixBuilder::assembleRayleighDamping(GlobalData& data, 
                                                     double freq1, double freq2,
                                                     double damp_ratio1, double damp_ratio2) {
    cout << "Montando matriz de amortecimento de Rayleigh..." << endl;
    
    // Frequências angulares
    double omega1 = 2.0 * M_PI * freq1;
    double omega2 = 2.0 * M_PI * freq2;
    
    // Sistema de equações para Rayleigh:
    // 2*xi = alpha/omega + beta*omega
    // Resolver para alpha e beta
    
    double det = 2.0 * (omega2 - omega1);
    data.alpha_rayleigh = (2.0 * damp_ratio1 * omega1 * omega2) / (omega1 + omega2) * 
                          (omega2 - omega1) / (omega2 + omega1);
    data.beta_rayleigh = 2.0 * damp_ratio1 / (omega1 + omega2);
    
    // Construir C = alpha*M + beta*K
    data.C = data.alpha_rayleigh * data.M + data.beta_rayleigh * data.K;
    
    cout << "Coeficientes Rayleigh: alpha = " << data.alpha_rayleigh 
         << ", beta = " << data.beta_rayleigh << endl;
}

// ============================================================================

void StiffnessMatrixBuilder::updateTangentStiffnessMatrix(GlobalData& data) {
    // Inicializar com K linear
    data.K_tangent = data.K;
    
    // Adicionar contribuição dos isoladores (reduzir rigidez nos nós da base)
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
            // Substituir rigidez tangente do isolador no ponto diagonal
            // Isto é uma simplificação: idealmente, seria uma matriz 3x3 no nó
            data.K_tangent(dof_global, dof_global) = isolator.k_tangent;
        }
    }
}
