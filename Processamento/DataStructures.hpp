/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#ifndef DATASTRUCTURES_HPP
#define DATASTRUCTURES_HPP

#include <vector>
#include <map>
#include <string>
#include <cmath>
#include <Eigen/Dense>

using namespace std;
using namespace Eigen;

// ============================================================================
// ESTRUTURAS BÁSICAS
// ============================================================================

struct Node {
    int id;
    double x, y, z;
    int fixity_x, fixity_y, fixity_z;  // 1 = fixo, 0 = livre
    double mass;  // massa nodal [kg]
};

struct Material {
    int id;
    double E;    // Módulo de elasticidade [kPa ou MPa]
    double G;    // Módulo de cisalhamento [kPa ou MPa]
    double rho;  // Densidade [kg/m³]
};

struct Section {
    int id;
    double A;    // Área [m²]
    double Iz;   // Inércia em z [m⁴]
    double Iy;   // Inércia em y [m⁴]
};

struct Element {
    int id;
    int node_i, node_j;  // Nós inicial e final
    int material_id;
    int section_id;
    double length;  // Comprimento do elemento [m]
};

// ============================================================================
// ISOLADOR SÍSMICO (MODELO BILINEAR)
// ============================================================================

struct BilinearIsolator {
    int id;
    int node_base;         // Nó de aplicação (base)
    int dof_direction;     // 0=X, 1=Y, 2=Z
    
    // Propriedades
    double k1;             // Rigidez elástica inicial [kN/m]
    double k2;             // Rigidez pós-plastificação (endurecimento) [kN/m]
    double Fy;             // Força de plastificação [kN]
    double uy;             // Deslocamento de cedência = Fy/k1
    
    // Amortecimento histerético
    double c_iso;          // Amortecimento viscoso do isolador [kN·s/m] (opcional)
    
    // Carga vertical (para FPS)
    double W;              // Peso/Carga vertical [kN]
    double R;              // Raio de curvatura (para FPS) [m]
    
    // Estado do isolador (atualizado a cada passo)
    double u_current;      // Deslocamento atual [m]
    double u_previous;     // Deslocamento anterior [m]
    double F_current;      // Força atual [kN]
    double F_previous;     // Força anterior [kN]
    double k_tangent;      // Rigidez tangente atual [kN/m]
    
    // Histórico para histerese
    vector<pair<double, double>> history;  // (deslocamento, força)
};

// ============================================================================
// DADOS GLOBAIS DA ESTRUTURA
// ============================================================================

struct GlobalData {
    // Topologia e propriedades
    vector<Node> nodes;
    vector<Element> elements;
    vector<Material> materials;
    vector<Section> sections;
    vector<BilinearIsolator> isolators;
    
    // Carregamento sísmico
    vector<double> time_series;      // Tempos [s]
    vector<double> accel_series;     // Acelerações [m/s²]
    vector<double> accel_series_y;   // Acelerações em Y [m/s²] (opcional)
    double excitation_scale_x = 1.0; // Escala da aceleracao em X
    double excitation_scale_y = 1.0; // Escala da aceleracao em Y
    double dt;                       // Passo de tempo [s]
    int n_steps;                     // Número de passos
    
    // Mapeamento de graus de liberdade
    // gdl_map[node_id] = {gdl_x, gdl_y, gdl_z} (-1 se fixo)
    map<int, vector<int>> gdl_map;
    int n_gdl;  // Total de graus de liberdade livres
    
    // Matrizes globais
    MatrixXd M;            // Matriz de massa [n_gdl × n_gdl]
    MatrixXd C;            // Matriz de amortecimento [n_gdl × n_gdl]
    MatrixXd K;            // Matriz de rigidez linear [n_gdl × n_gdl]
    MatrixXd K_tangent;    // Matriz de rigidez tangente [n_gdl × n_gdl]
    
    // Coeficientes de Rayleigh
    double alpha_rayleigh;
    double beta_rayleigh;
    
    // Parâmetros de Newmark-Beta
    double gamma_newmark = 0.5;
    double beta_newmark = 0.25;
    
    // Parâmetros de convergência
    double tolerance = 1e-6;
    int max_iterations = 50;
};

// ============================================================================
// RESPOSTA TEMPORAL
// ============================================================================

struct TimeHistoryData {
    vector<double> times;              // Tempos [s]
    MatrixXd displacements;            // Deslocamentos [n_steps × n_gdl]
    MatrixXd velocities;               // Velocidades [n_steps × n_gdl]
    MatrixXd accelerations;            // Acelerações [n_steps × n_gdl]
    MatrixXd isolator_forces;          // Forças nos isoladores [n_steps × n_iso]
    
    int n_steps;
    int n_gdl;
    int n_isolators;
    
    void initialize(int n_steps_, int n_gdl_, int n_isolators_) {
        n_steps = n_steps_;
        n_gdl = n_gdl_;
        n_isolators = n_isolators_;
        
        times.resize(n_steps);
        displacements.setZero(n_steps, n_gdl);
        velocities.setZero(n_steps, n_gdl);
        accelerations.setZero(n_steps, n_gdl);
        isolator_forces.setZero(n_steps, n_isolators);
    }
};

#endif // DATASTRUCTURES_HPP
