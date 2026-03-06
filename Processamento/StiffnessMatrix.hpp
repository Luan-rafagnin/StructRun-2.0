/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#ifndef STIFFNESSMATRIX_HPP
#define STIFFNESSMATRIX_HPP

#include "DataStructures.hpp"
#include <map>

class StiffnessMatrixBuilder {
public:
    // Montar sistema global de GDLs (criar mapeamento)
    static void setupDOFs(GlobalData& data);
    
    // Montar matriz de massa global (concentrada nos nós)
    static void assembleMassMatrix(GlobalData& data);
    
    // Montar matriz de rigidez linear (usando método de rigidez direta)
    static void assembleStiffnessMatrix(GlobalData& data);
    
    // Montar matriz de amortecimento de Rayleigh
    static void assembleRayleighDamping(GlobalData& data, double freq1, double freq2, 
                                       double damp_ratio1, double damp_ratio2);
    
    // Montar matriz de rigidez tangente (atualizada a cada iteração)
    static void updateTangentStiffnessMatrix(GlobalData& data);
    
    // Calcular matriz local de um elemento 2D (viga)
    static MatrixXd assembleLocalStiffnessBeam2D(const Element& elem, 
                                                  const Material& material, 
                                                  const Section& section);
    
    // Transformação de coordenadas (matriz de rotação)
    static MatrixXd getTransformationMatrix(double L, double dx, double dy);
    
private:
    // Auxiliares
    static int getGlobalDOF(const GlobalData& data, int node_id, int dof_local);
    static double getElementLength(const GlobalData& data, const Element& elem);
};

#endif // STIFFNESSMATRIX_HPP
