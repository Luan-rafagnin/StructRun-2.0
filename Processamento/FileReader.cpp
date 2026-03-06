/**
 * Polytechnic Institute of Viseu
 * School of Technology and Management of Viseu
 *
 * @author Gilberto Rouxinol
 * @author Luan Paulo Rafagnin
 * @version 01.2026
 */

#include "FileReader.hpp"
#include <algorithm>
#include <cctype>
#include <cmath>

string FileReader::trim(const string& str) {
    size_t first = str.find_first_not_of(" \t\r\n");
    if (first == string::npos) return "";
    size_t last = str.find_last_not_of(" \t\r\n");
    return str.substr(first, (last - first + 1));
}

bool FileReader::isComment(const string& line) {
    string trimmed = trim(line);
    return trimmed.empty() || trimmed[0] == '#';
}

vector<string> FileReader::split(const string& line) {
    // Substitui pipes por espaços para tratar arquivos com '|' como separador
    string clean = line;
    for (auto& c : clean) {
        if (c == '|') c = ' ';
    }

    vector<string> tokens;
    stringstream ss(clean);
    string token;
    while (ss >> token) {
        tokens.push_back(token);
    }
    return tokens;
}

// ============================================================================

void FileReader::readStructureFile(const string& filename, GlobalData& data) {
    ifstream file(filename);
    if (!file.is_open()) {
        cerr << "Erro: Nao foi possivel abrir arquivo: " << filename << endl;
        exit(1);
    }
    
    string line;
    int current_section = 0;  // Rastreia qual seção está sendo lida
    bool reading_nodes = false;
    bool reading_elements = false;
    bool reading_areas = false;
    bool reading_inertia = false;
    bool reading_fixities = false;
    bool reading_isolators = false;
    bool reading_masses = false;
    bool reading_E = false;
    bool reading_G = false;
    int nodes_count = 0;
    int elements_count = 0;
    
    cout << "Lendo arquivo de estrutura: " << filename << endl;
    
    while (getline(file, line)) {
        if (isComment(line)) continue;
        
        string trimmed = trim(line);
        if (trimmed.empty()) continue;

        try {
        // ===== DETECTAR SEÇÕES (formato com colchetes) =====
        if (trimmed.find("[1]") != string::npos) { current_section = 1; continue; }
        if (trimmed.find("[2]") != string::npos) { current_section = 2; continue; }
        if (trimmed.find("[3]") != string::npos) { current_section = 3; continue; }
        if (trimmed.find("[4]") != string::npos) { current_section = 4; continue; }
        if (trimmed.find("[5]") != string::npos) { current_section = 5; continue; }
        if (trimmed.find("[6]") != string::npos) { current_section = 6; continue; }
        if (trimmed.find("[7]") != string::npos && trimmed.find("[7.") == string::npos) { current_section = 7; continue; }
        if (trimmed.find("[7.1]") != string::npos) { current_section = 71; continue; }
        if (trimmed.find("[7.2]") != string::npos) { current_section = 72; continue; }
        if (trimmed.find("[8]") != string::npos) { current_section = 8; continue; }

        // Ignorar completamente a seção [6] RÓTULAS (não suportada)
        if (current_section == 6) continue;
        // Ignorar carregamentos [8] (não usados na dinâmica atual)
        if (current_section == 8) continue;
        
        // ===== DETECTAR SEÇÕES (formato alternativo com "List of") =====
        if (trimmed.find("Number of nodes") != string::npos) {
            reading_nodes = true;
            reading_elements = false;
            continue;
        }
        if (trimmed.find("List of nodes") != string::npos) {
            continue;  // Skip header line
        }
        if (trimmed.find("Number of elements") != string::npos) {
            reading_nodes = false;
            reading_elements = true;
            continue;
        }
        if (trimmed.find("List of elements") != string::npos) {
            continue;  // Skip header line
        }
        if (trimmed.find("Elasticity modulus") != string::npos) {
            reading_elements = false;
            reading_E = true;
            continue;
        }
        if (trimmed.find("Elements areas") != string::npos) {
            reading_areas = true;
            continue;
        }
        if (trimmed.find("Elements inertia") != string::npos) {
            reading_areas = false;
            reading_inertia = true;
            continue;
        }
        if (trimmed.find("Shear modulus") != string::npos) {
            reading_G = true;
            continue;
        }
        if (trimmed.find("Fixities") != string::npos) {
            reading_inertia = false;
            reading_fixities = true;
            continue;
        }
        if (trimmed.find("Number of isolators") != string::npos) {
            reading_fixities = false;
            reading_isolators = true;
            continue;
        }
        if (trimmed.find("Isolator Properties") != string::npos) {
            reading_isolators = true;
            continue;
        }
        if (trimmed.find("Nodal masses") != string::npos) {
            reading_fixities = false;
            reading_isolators = false;
            reading_masses = true;
            continue;
        }
        
        // ===== MATERIAIS (formato com colchetes) =====
        if (current_section == 2 && trimmed.find("ID:") != string::npos) {
            Material mat;
            mat.id = stoi(split(trimmed)[1]);
            
            getline(file, line);
            while (isComment(line) || trim(line).empty()) getline(file, line);
            {
                string t = trim(line);
                vector<string> tok = split(t);
                if (!tok.empty() && tok[0] == "E:") {
                    mat.E = stod(tok[1]);
                }
            }
            
            getline(file, line);
            while (isComment(line) || trim(line).empty()) getline(file, line);
            {
                string t = trim(line);
                vector<string> tok = split(t);
                if (!tok.empty() && tok[0] == "v:") {
                    double nu = stod(tok[1]);
                    mat.G = mat.E / (2.0 * (1.0 + nu));
                } else if (!tok.empty() && tok[0] == "G:") {
                    mat.G = stod(tok[1]);
                }
            }
            
            mat.rho = 0.0;
            data.materials.push_back(mat);
        }

        // ===== MATERIAIS (formato "List of") =====
        if (reading_E && (trimmed[0] == '-' || (trimmed[0] >= '0' && trimmed[0] <= '9'))) {
            double E_val = stod(trimmed);
            if (data.materials.empty()) {
                Material mat;
                mat.id = 1;
                mat.E = E_val;
                mat.G = 0.0;
                mat.rho = 0.0;
                data.materials.push_back(mat);
            } else {
                data.materials[0].E = E_val;
            }
            reading_E = false;
            continue;
        }
        if (reading_G && (trimmed[0] == '-' || (trimmed[0] >= '0' && trimmed[0] <= '9'))) {
            double G_val = stod(trimmed);
            if (data.materials.empty()) {
                Material mat;
                mat.id = 1;
                mat.E = 0.0;
                mat.G = G_val;
                mat.rho = 0.0;
                data.materials.push_back(mat);
            } else {
                data.materials[0].G = G_val;
            }
            reading_G = false;
            continue;
        }
        
        // ===== SEÇÕES =====
        if (current_section == 3 && trimmed.find("ID:") != string::npos) {
            Section sec;
            sec.id = stoi(split(trimmed)[1]);
            
            getline(file, line);
            while (isComment(line) || trim(line).empty()) getline(file, line);
            if (trim(line).find("A:") != string::npos) {
                sec.A = stod(split(trim(line))[1]);
            }
            
            getline(file, line);
            while (isComment(line) || trim(line).empty()) getline(file, line);
            if (trim(line).find("Iz:") != string::npos) {
                sec.Iz = stod(split(trim(line))[1]);
            }
            
            sec.Iy = sec.Iz;
            data.sections.push_back(sec);
        }
        
        // ===== NÓS (formato com brackets ou "List of") =====
        if ((current_section == 4 || reading_nodes) && 
            trimmed.find("NO_ID") == string::npos &&
            trimmed[0] >= '0' && trimmed[0] <= '9') {
            
            vector<string> tokens = split(trimmed);
            if (tokens.size() >= 3) {
                int id = stoi(tokens[0]);
                double x = stod(tokens[1]);
                double y = stod(tokens[2]);
                double z = tokens.size() > 3 ? stod(tokens[3]) : 0.0;
                
                Node node;
                node.id = id;
                node.x = x;
                node.y = y;
                node.z = z;
                node.fixity_x = 0;
                node.fixity_y = 0;
                node.fixity_z = 0;
                node.mass = 0.0;
                
                data.nodes.push_back(node);
            }
        }
        
        // ===== BARRAS (formato com brackets ou "List of") =====
        if ((current_section == 5 || reading_elements) && 
            trimmed.find("BARRA_ID") == string::npos &&
            trimmed.find("Node_i") == string::npos &&
            trimmed[0] >= '0' && trimmed[0] <= '9') {
            
            vector<string> tokens = split(trimmed);
            if (tokens.size() >= 3) {
                int id = stoi(tokens[0]);
                int node_i = stoi(tokens[1]);
                int node_j = stoi(tokens[2]);
                int mat_id = tokens.size() > 3 ? stoi(tokens[3]) : 1;
                int sec_id = tokens.size() > 4 ? stoi(tokens[4]) : 1;
                double length = 0.0;
                if (tokens.size() > 5) {
                    length = stod(tokens[5]);
                } else {
                    // Calcular comprimento a partir das coordenadas dos nós
                    const Node* ni = nullptr;
                    const Node* nj = nullptr;
                    for (const auto& n : data.nodes) {
                        if (n.id == node_i) ni = &n;
                        if (n.id == node_j) nj = &n;
                    }
                    if (ni && nj) {
                        double dx = nj->x - ni->x;
                        double dy = nj->y - ni->y;
                        length = sqrt(dx * dx + dy * dy);
                    }
                }
                
                Element elem;
                elem.id = id;
                elem.node_i = node_i;
                elem.node_j = node_j;
                elem.material_id = mat_id;
                elem.section_id = sec_id;
                elem.length = length;
                
                data.elements.push_back(elem);
            }
        }
        
        // ===== ÁREAS =====
        if (reading_areas && trimmed[0] >= '0' && trimmed[0] <= '9') {
            vector<string> tokens = split(trimmed);
            if (tokens.size() >= 2) {
                int elem_id = stoi(tokens[0]);
                double area = stod(tokens[1]);

                // Garantir que exista ao menos uma seção
                if (data.sections.empty()) {
                    Section sec;
                    sec.id = 1;
                    sec.A = area;
                    sec.Iz = 0.0;
                    sec.Iy = 0.0;
                    data.sections.push_back(sec);
                }
                
                for (auto& elem : data.elements) {
                    if (elem.id == elem_id) {
                        for (auto& sec : data.sections) {
                            if (sec.id == elem.section_id) {
                                sec.A = area;
                                break;
                            }
                        }
                        break;
                    }
                }
            }
        }
        
        // ===== INÉRCIAS =====
        if (reading_inertia && trimmed[0] >= '0' && trimmed[0] <= '9') {
            vector<string> tokens = split(trimmed);
            if (tokens.size() >= 2) {
                int elem_id = stoi(tokens[0]);
                double inertia = stod(tokens[1]);

                // Garantir que exista ao menos uma seção
                if (data.sections.empty()) {
                    Section sec;
                    sec.id = 1;
                    sec.A = 0.0;
                    sec.Iz = inertia;
                    sec.Iy = inertia;
                    data.sections.push_back(sec);
                }
                
                for (auto& elem : data.elements) {
                    if (elem.id == elem_id) {
                        for (auto& sec : data.sections) {
                            if (sec.id == elem.section_id) {
                                sec.Iz = inertia;
                                sec.Iy = inertia;
                                break;
                            }
                        }
                        break;
                    }
                }
            }
        }
        
        // ===== APOIOS =====
        if ((current_section == 7 || reading_fixities) && 
            trimmed.find("NO_ID") == string::npos &&
            trimmed[0] >= '0' && trimmed[0] <= '9') {
            
            vector<string> tokens = split(trimmed);
            if (tokens.size() >= 4) {
                int node_id = stoi(tokens[0]);
                int fixity_x = stoi(tokens[1]);
                int fixity_y = stoi(tokens[2]);
                int fixity_z = stoi(tokens[3]);
                
                for (auto& node : data.nodes) {
                    if (node.id == node_id) {
                        node.fixity_x = fixity_x;
                        node.fixity_y = fixity_y;
                        node.fixity_z = fixity_z;
                        break;
                    }
                }
            }
        }
        
        // ===== ISOLADORES SÍSMICOS =====
        if ((current_section == 71 || reading_isolators) && 
            trimmed.find("NO_APOIO") == string::npos &&
            trimmed[0] >= '0' && trimmed[0] <= '9') {
            
            vector<string> tokens = split(trimmed);
            if (tokens.size() >= 5) {
                BilinearIsolator iso;
                // Formatos suportados:
                // [7.1] ID  NO  k1  k2  Fy [W R]
                // "Number of isolators" + "Isolator Properties (SupportNode ElementId k1 k2 Fy [W R])"
                // Usa sempre a primeira coluna como ID e a segunda como nó de apoio; ignora ElementId se presente.
                iso.id = stoi(tokens[0]);
                iso.node_base = stoi(tokens[1]);
                iso.dof_direction = 0;
                iso.k1 = stod(tokens[2]);
                iso.k2 = stod(tokens[3]);
                iso.Fy = stod(tokens[4]);
                iso.uy = iso.Fy / iso.k1;
                iso.c_iso = 0.0;
                // Se houver coluna de ElementId, desloca W/R em +1 posição (tokens[5]/[6])
                if (tokens.size() >= 7) {
                    iso.W = stod(tokens[tokens.size() - 2]);
                    iso.R = stod(tokens[tokens.size() - 1]);
                } else {
                    iso.W = 0.0;
                    iso.R = 0.0;
                }
                
                iso.u_current = 0.0;
                iso.u_previous = 0.0;
                iso.F_current = 0.0;
                iso.F_previous = 0.0;
                iso.k_tangent = iso.k1;
                
                data.isolators.push_back(iso);
            }
        }
        
        // ===== MASSAS NODAIS =====
        if ((current_section == 72 || reading_masses) && 
            trimmed.find("NO_ID") == string::npos &&
            trimmed[0] >= '0' && trimmed[0] <= '9') {
            
            vector<string> tokens = split(trimmed);
            if (tokens.size() >= 2) {
                int node_id = stoi(tokens[0]);
                double mass = stod(tokens[1]);
                
                for (auto& node : data.nodes) {
                    if (node.id == node_id) {
                        node.mass = mass;
                        break;
                    }
                }
            }
        }

        } catch (const exception& e) {
            cerr << "ERRO ao parsear linha: " << trimmed.substr(0, 120) << " => " << e.what() << endl;
            throw;
        }
    }
    
    file.close();
    cout << "Estrutura carregada: " << data.nodes.size() << " nos, " 
         << data.elements.size() << " elementos, " 
         << data.isolators.size() << " isoladores" << endl;
}

// ============================================================================

void FileReader::readAccelerogramFile(const string& filename, GlobalData& data) {
    ifstream file(filename);
    if (!file.is_open()) {
        cerr << "Erro: Nao foi possivel abrir arquivo: " << filename << endl;
        exit(1);
    }
    
    string line;
    cout << "Lendo acelerograma: " << filename << endl;
    
    while (getline(file, line)) {
        if (isComment(line)) continue;
        
        string trimmed = trim(line);
        if (trimmed.empty()) continue;
        
        vector<string> tokens = split(trimmed);
        if (tokens.size() >= 2) {
            double time = stod(tokens[0]);
            double accel = stod(tokens[1]);
            
            data.time_series.push_back(time);
            data.accel_series.push_back(accel);
        }
    }
    
    file.close();
    
    data.n_steps = data.time_series.size();
    if (data.n_steps > 1) {
        data.dt = data.time_series[1] - data.time_series[0];
    }
    
    cout << "Acelerograma carregado: " << data.n_steps << " passos com dt = " 
         << data.dt << " s" << endl;
}

// ============================================================================

void FileReader::applyIsolatorFixities(GlobalData& data) {
    if (data.isolators.empty()) {
        return;  // Sem isoladores, nada a fazer
    }
    
    cout << "\nAplicando restrições dos isoladores:" << endl;
    
    for (const auto& isolator : data.isolators) {
        // Encontrar o nó onde o isolador está
        for (auto& node : data.nodes) {
            if (node.id == isolator.node_base) {
                // Quando há isolador, o nó NÃO pode ser restringido na horizontal (X)
                if (node.fixity_x == 1) {
                    cout << "  Nó " << node.id << ": liberando movimento horizontal (X)" << endl;
                    node.fixity_x = 0;
                }
                break;
            }
        }
    }
}
