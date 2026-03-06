#include <algorithm>
#include <array>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

#ifdef _WIN32
#include <direct.h>
#else
#include <sys/stat.h>
#include <sys/types.h>
#endif

using Vec6 = std::array<double, 6>;
using Mat6 = std::array<std::array<double, 6>, 6>;

struct Node {
    int id;
    double x;
    double y;
};

struct Element {
    int id;
    int ni;
    int nj;
    double E;
    double G;
    double A;
    double I;
    double w1;
    double w2;
    std::array<int, 6> releases;
    Mat6 kLocal;
    Vec6 fFixedEndLocal;

    Element() : id(0), ni(0), nj(0), E(0.0), G(0.0), A(0.0), I(0.0), w1(0.0), w2(0.0), releases{{0,0,0,0,0,0}}, kLocal(), fFixedEndLocal() {}
};

struct EndForces {
    double N1;
    double V1;
    double M1;
    double N2;
    double V2;
    double M2;
    Vec6 fFinalLocal;

    EndForces() : N1(0.0), V1(0.0), M1(0.0), N2(0.0), V2(0.0), M2(0.0), fFinalLocal() {}
};

struct Model {
    std::vector<Node> nodes;
    std::vector<Element> elements;
    std::unordered_map<int, std::array<int, 3> > supports;
    std::unordered_map<int, Vec6> elementReleases;
    std::unordered_map<int, std::array<double, 3> > nodalLoads;
};

static std::string trim(const std::string& s) {
    size_t b = 0;
    while (b < s.size() && std::isspace(static_cast<unsigned char>(s[b]))) {
        ++b;
    }
    size_t e = s.size();
    while (e > b && std::isspace(static_cast<unsigned char>(s[e - 1]))) {
        --e;
    }
    return s.substr(b, e - b);
}

static bool startsWith(const std::string& text, const std::string& prefix) {
    if (text.size() < prefix.size()) {
        return false;
    }
    for (size_t i = 0; i < prefix.size(); ++i) {
        if (std::tolower(static_cast<unsigned char>(text[i])) != std::tolower(static_cast<unsigned char>(prefix[i]))) {
            return false;
        }
    }
    return true;
}

static bool fileExists(const std::string& path) {
    std::ifstream f(path.c_str());
    return f.good();
}

static std::string pathJoin(const std::string& a, const std::string& b) {
    if (a.empty()) {
        return b;
    }
    char sep = '\\';
    if (a[a.size() - 1] == '/' || a[a.size() - 1] == '\\') {
        return a + b;
    }
    return a + sep + b;
}

static std::string dirnameOf(const std::string& path) {
    size_t p1 = path.find_last_of('/');
    size_t p2 = path.find_last_of('\\');
    size_t p = std::string::npos;
    if (p1 == std::string::npos) {
        p = p2;
    } else if (p2 == std::string::npos) {
        p = p1;
    } else {
        p = std::max(p1, p2);
    }
    if (p == std::string::npos) {
        return std::string();
    }
    return path.substr(0, p);
}

static std::string basenameOf(const std::string& path) {
    size_t p1 = path.find_last_of('/');
    size_t p2 = path.find_last_of('\\');
    size_t p = std::string::npos;
    if (p1 == std::string::npos) {
        p = p2;
    } else if (p2 == std::string::npos) {
        p = p1;
    } else {
        p = std::max(p1, p2);
    }
    if (p == std::string::npos) {
        return path;
    }
    return path.substr(p + 1);
}

static void ensureDir(const std::string& path) {
    if (path.empty()) {
        return;
    }
#ifdef _WIN32
    _mkdir(path.c_str());
#else
    mkdir(path.c_str(), 0755);
#endif
}

static std::vector<std::string> readLines(const std::string& filePath) {
    std::ifstream in(filePath.c_str());
    if (!in.is_open()) {
        throw std::runtime_error("Nao foi possivel abrir arquivo de entrada: " + filePath);
    }
    std::vector<std::string> lines;
    std::string line;
    while (std::getline(in, line)) {
        std::string t = trim(line);
        if (!t.empty()) {
            lines.push_back(t);
        }
    }
    return lines;
}

static std::vector<double> parseNumbers(const std::string& line) {
    std::vector<double> values;
    std::istringstream ss(line);
    double v = 0.0;
    while (ss >> v) {
        values.push_back(v);
    }
    return values;
}

static int parseIntLine(const std::vector<std::string>& lines, size_t& i) {
    if (i >= lines.size()) {
        throw std::runtime_error("Fim inesperado do arquivo ao ler inteiro.");
    }
    int v = std::atoi(lines[i].c_str());
    ++i;
    return v;
}

static double parseDoubleLine(const std::vector<std::string>& lines, size_t& i) {
    if (i >= lines.size()) {
        throw std::runtime_error("Fim inesperado do arquivo ao ler real.");
    }
    double v = std::atof(lines[i].c_str());
    ++i;
    return v;
}

static Model parseFrontendLegacyInput(const std::string& inputPath) {
    std::vector<std::string> lines = readLines(inputPath);
    Model model;

    size_t i = 0;
    int nNodes = 0;
    int nElems = 0;
    double defaultE = 0.0;
    double defaultG = 0.0;

    std::unordered_map<int, double> areaByElem;
    std::unordered_map<int, double> inertiaByElem;
    std::unordered_map<int, double> eByElem;
    std::unordered_map<int, double> gByElem;
    std::unordered_map<int, std::pair<double, double> > distByElem;

    while (i < lines.size()) {
        const std::string& token = lines[i];

        if (startsWith(token, "Read mode")) {
            ++i;
            (void)parseIntLine(lines, i);
            continue;
        }

        if (startsWith(token, "Number of nodes")) {
            ++i;
            nNodes = parseIntLine(lines, i);
            if (i < lines.size() && startsWith(lines[i], "List of nodes")) {
                ++i;
            }
            for (int k = 0; k < nNodes; ++k) {
                std::vector<double> nums = parseNumbers(lines[i++]);
                if (nums.size() < 3) {
                    throw std::runtime_error("Linha de no invalida.");
                }
                Node n;
                n.id = static_cast<int>(nums[0]);
                n.x = nums[1];
                n.y = nums[2];
                model.nodes.push_back(n);
            }
            continue;
        }

        if (startsWith(token, "Number of Elements")) {
            ++i;
            nElems = parseIntLine(lines, i);
            if (i < lines.size() && startsWith(lines[i], "List of elements")) {
                ++i;
            }
            for (int k = 0; k < nElems; ++k) {
                std::vector<double> nums = parseNumbers(lines[i++]);
                if (nums.size() < 3) {
                    throw std::runtime_error("Linha de elemento invalida.");
                }
                Element e;
                e.id = static_cast<int>(nums[0]);
                e.ni = static_cast<int>(nums[1]);
                e.nj = static_cast<int>(nums[2]);
                model.elements.push_back(e);
            }
            continue;
        }

        if (startsWith(token, "Elasticity modulus")) {
            ++i;
            defaultE = parseDoubleLine(lines, i);
            continue;
        }

        if (startsWith(token, "Shear modulus")) {
            ++i;
            defaultG = parseDoubleLine(lines, i);
            continue;
        }

        if (startsWith(token, "Elements areas")) {
            ++i;
            for (int k = 0; k < nElems && i < lines.size(); ++k) {
                std::vector<double> nums = parseNumbers(lines[i++]);
                if (nums.size() >= 2) {
                    areaByElem[static_cast<int>(nums[0])] = nums[1];
                }
            }
            continue;
        }

        if (startsWith(token, "Elements inertia")) {
            ++i;
            for (int k = 0; k < nElems && i < lines.size(); ++k) {
                std::vector<double> nums = parseNumbers(lines[i++]);
                if (nums.size() >= 2) {
                    inertiaByElem[static_cast<int>(nums[0])] = nums[1];
                }
            }
            continue;
        }

        if (startsWith(token, "Elements elasticity")) {
            ++i;
            for (int k = 0; k < nElems && i < lines.size(); ++k) {
                std::vector<double> nums = parseNumbers(lines[i++]);
                if (nums.size() >= 2) {
                    eByElem[static_cast<int>(nums[0])] = nums[1];
                }
            }
            continue;
        }

        if (startsWith(token, "Elements shear modulus")) {
            ++i;
            for (int k = 0; k < nElems && i < lines.size(); ++k) {
                std::vector<double> nums = parseNumbers(lines[i++]);
                if (nums.size() >= 2) {
                    gByElem[static_cast<int>(nums[0])] = nums[1];
                }
            }
            continue;
        }

        if (startsWith(token, "Fixitie")) {
            ++i;
            for (int k = 0; k < nNodes && i < lines.size(); ++k) {
                std::vector<double> nums = parseNumbers(lines[i++]);
                if (nums.size() >= 4) {
                    model.supports[static_cast<int>(nums[0])] = {{
                        static_cast<int>(nums[1]), static_cast<int>(nums[2]), static_cast<int>(nums[3])
                    }};
                }
            }
            continue;
        }

        if (startsWith(token, "Distributed loads")) {
            ++i;
            for (int k = 0; k < nElems && i < lines.size(); ++k) {
                std::vector<double> nums = parseNumbers(lines[i++]);
                if (nums.size() >= 3) {
                    distByElem[static_cast<int>(nums[0])] = std::make_pair(nums[1], nums[2]);
                } else if (nums.size() >= 2) {
                    distByElem[static_cast<int>(nums[0])] = std::make_pair(nums[1], nums[1]);
                }
            }
            continue;
        }

        if (startsWith(token, "Nodal loads")) {
            ++i;
            for (int k = 0; k < nNodes && i < lines.size(); ++k) {
                std::vector<double> nums = parseNumbers(lines[i++]);
                if (nums.size() >= 4) {
                    model.nodalLoads[static_cast<int>(nums[0])] = {{nums[1], nums[2], nums[3]}};
                }
            }
            continue;
        }

        if (startsWith(token, "Element releases")) {
            ++i;
            for (int k = 0; k < nElems && i < lines.size(); ++k) {
                std::vector<double> nums = parseNumbers(lines[i++]);
                if (nums.size() >= 7) {
                    int elemId = static_cast<int>(nums[0]);
                    Vec6 r = {{nums[1], nums[2], nums[3], nums[4], nums[5], nums[6]}};
                    model.elementReleases[elemId] = r;
                }
            }
            continue;
        }

        ++i;
    }

    for (size_t ii = 0; ii < model.elements.size(); ++ii) {
        Element& e = model.elements[ii];
        e.A = areaByElem.count(e.id) ? areaByElem[e.id] : 0.01;
        e.I = inertiaByElem.count(e.id) ? inertiaByElem[e.id] : 8.333e-6;
        e.E = eByElem.count(e.id) ? eByElem[e.id] : defaultE;
        e.G = gByElem.count(e.id) ? gByElem[e.id] : defaultG;
        if (distByElem.count(e.id)) {
            e.w1 = distByElem[e.id].first;
            e.w2 = distByElem[e.id].second;
        }
        if (model.elementReleases.count(e.id)) {
            Vec6 rel = model.elementReleases[e.id];
            for (int d = 0; d < 6; ++d) {
                e.releases[d] = (std::abs(rel[d]) > 0.5) ? 1 : 0;
            }
        }
    }

    std::sort(model.nodes.begin(), model.nodes.end(), [](const Node& a, const Node& b) { return a.id < b.id; });
    std::sort(model.elements.begin(), model.elements.end(), [](const Element& a, const Element& b) { return a.id < b.id; });
    return model;
}

static Mat6 zeroMat6() {
    Mat6 m;
    for (int i = 0; i < 6; ++i) {
        for (int j = 0; j < 6; ++j) {
            m[i][j] = 0.0;
        }
    }
    return m;
}

static Vec6 zeroVec6() {
    Vec6 v = {{0.0, 0.0, 0.0, 0.0, 0.0, 0.0}};
    return v;
}

static Mat6 transpose(const Mat6& a) {
    Mat6 t = zeroMat6();
    for (int i = 0; i < 6; ++i) {
        for (int j = 0; j < 6; ++j) {
            t[i][j] = a[j][i];
        }
    }
    return t;
}

static Vec6 matVec(const Mat6& a, const Vec6& x) {
    Vec6 y = zeroVec6();
    for (int i = 0; i < 6; ++i) {
        for (int j = 0; j < 6; ++j) {
            y[i] += a[i][j] * x[j];
        }
    }
    return y;
}

static Mat6 matMul(const Mat6& a, const Mat6& b) {
    Mat6 c = zeroMat6();
    for (int i = 0; i < 6; ++i) {
        for (int k = 0; k < 6; ++k) {
            if (std::abs(a[i][k]) < 1e-18) {
                continue;
            }
            for (int j = 0; j < 6; ++j) {
                c[i][j] += a[i][k] * b[k][j];
            }
        }
    }
    return c;
}

static std::pair<double, double> elementDirectionCosines(const Node& ni, const Node& nj, double& L) {
    const double dx = nj.x - ni.x;
    const double dy = nj.y - ni.y;
    L = std::sqrt(dx * dx + dy * dy);
    if (L < 1e-12) {
        throw std::runtime_error("Elemento com comprimento nulo.");
    }
    return std::make_pair(dx / L, dy / L);
}

static Mat6 buildRotationMatrix(double c, double s) {
    Mat6 R = zeroMat6();
    R[0][0] = c;   R[0][1] = s;
    R[1][0] = -s;  R[1][1] = c;
    R[2][2] = 1.0;
    R[3][3] = c;   R[3][4] = s;
    R[4][3] = -s;  R[4][4] = c;
    R[5][5] = 1.0;
    return R;
}

static Mat6 buildLocalStiffnessEuler(double E, double A, double I, double L, const std::array<int, 6>& releases) {
    const double EA_L = E * A / L;
    const double EI = E * I;
    const double k1 = 12.0 * EI / (L * L * L);
    const double k2 = 6.0 * EI / (L * L);
    const double k3 = 4.0 * EI / L;
    const double k4 = 2.0 * EI / L;

    Mat6 k = zeroMat6();
    k[0][0] = EA_L;   k[0][3] = -EA_L;
    k[3][0] = -EA_L;  k[3][3] = EA_L;

    k[1][1] = k1;   k[1][2] = k2;   k[1][4] = -k1;  k[1][5] = k2;
    k[2][1] = k2;   k[2][2] = k3;   k[2][4] = -k2;  k[2][5] = k4;
    k[4][1] = -k1;  k[4][2] = -k2;  k[4][4] = k1;   k[4][5] = -k2;
    k[5][1] = k2;   k[5][2] = k4;   k[5][4] = -k2;  k[5][5] = k3;

    for (int d = 0; d < 6; ++d) {
        if (releases[d] == 0) {
            continue;
        }
        for (int j = 0; j < 6; ++j) {
            k[d][j] = 0.0;
            k[j][d] = 0.0;
        }
        k[d][d] = 1e-12;
    }
    return k;
}

static Vec6 computeFixedEndLocal(double w1, double w2, double L) {
    Vec6 f = zeroVec6();
    if (std::abs(w1) < 1e-14 && std::abs(w2) < 1e-14) {
        return f;
    }
    f[1] = L * (7.0 * w1 + 3.0 * w2) / 20.0;
    f[2] = L * L * (3.0 * w1 + 2.0 * w2) / 60.0;
    f[4] = L * (3.0 * w1 + 7.0 * w2) / 20.0;
    f[5] = -L * L * (2.0 * w1 + 3.0 * w2) / 60.0;
    return f;
}

static std::vector<double> solveLinearSystem(std::vector<std::vector<double> > A, std::vector<double> b) {
    const int n = static_cast<int>(A.size());
    for (int k = 0; k < n; ++k) {
        int pivot = k;
        double best = std::abs(A[k][k]);
        for (int i = k + 1; i < n; ++i) {
            double v = std::abs(A[i][k]);
            if (v > best) {
                best = v;
                pivot = i;
            }
        }
        if (best < 1e-16) {
            throw std::runtime_error("Matriz singular (pivot ~ 0).");
        }
        if (pivot != k) {
            std::swap(A[pivot], A[k]);
            std::swap(b[pivot], b[k]);
        }
        const double akk = A[k][k];
        for (int i = k + 1; i < n; ++i) {
            const double factor = A[i][k] / akk;
            if (std::abs(factor) < 1e-18) {
                continue;
            }
            A[i][k] = 0.0;
            for (int j = k + 1; j < n; ++j) {
                A[i][j] -= factor * A[k][j];
            }
            b[i] -= factor * b[k];
        }
    }

    std::vector<double> x(n, 0.0);
    for (int i = n - 1; i >= 0; --i) {
        double sum = b[i];
        for (int j = i + 1; j < n; ++j) {
            sum -= A[i][j] * x[j];
        }
        x[i] = sum / A[i][i];
    }
    return x;
}

static std::unordered_map<int, int> nodeIndexMap(const std::vector<Node>& nodes) {
    std::unordered_map<int, int> map;
    for (int i = 0; i < static_cast<int>(nodes.size()); ++i) {
        map[nodes[i].id] = i;
    }
    return map;
}

static std::array<int, 6> elementGlobalDofs(const Element& e, const std::unordered_map<int, int>& idxByNode) {
    const int i = idxByNode.at(e.ni);
    const int j = idxByNode.at(e.nj);
    return {{3 * i + 0, 3 * i + 1, 3 * i + 2, 3 * j + 0, 3 * j + 1, 3 * j + 2}};
}

static EndForces computeElementEndForces(const Element& e,
                                         const std::unordered_map<int, int>& idxByNode,
                                         const std::vector<double>& D,
                                         const Mat6& R) {
    const std::array<int, 6> dofs = elementGlobalDofs(e, idxByNode);

    Vec6 dGlobal = zeroVec6();
    for (int a = 0; a < 6; ++a) {
        dGlobal[a] = D[dofs[a]];
    }

    const Vec6 dLocal = matVec(R, dGlobal);
    const Vec6 fStageII = matVec(e.kLocal, dLocal);

    Vec6 fFinal = zeroVec6();
    for (int a = 0; a < 6; ++a) {
        fFinal[a] = fStageII[a] + e.fFixedEndLocal[a];
    }

    EndForces out;
    out.N1 = fFinal[0];
    out.V1 = fFinal[1];
    out.M1 = fFinal[2];
    out.N2 = fFinal[3];
    out.V2 = fFinal[4];
    out.M2 = fFinal[5];
    out.fFinalLocal = fFinal;
    return out;
}

static std::string capFirst(const std::string& s) {
    if (s.empty()) {
        return s;
    }
    std::string out = s;
    out[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(out[0])));
    return out;
}

int main(int argc, char** argv) {
    try {
        std::string inputName;
        if (argc >= 2) {
            inputName = argv[1];
        } else {
            if (!std::getline(std::cin, inputName)) {
                std::cerr << "Nenhum arquivo de entrada informado.\n";
                return 1;
            }
        }
        inputName = trim(inputName);
        if (inputName.empty()) {
            std::cerr << "Nome de entrada vazio.\n";
            return 1;
        }

        std::string inputPath = inputName;
        if (!fileExists(inputPath)) {
            inputPath = pathJoin("..\\InputStructures", inputName);
        }
        if (!fileExists(inputPath)) {
            throw std::runtime_error("Arquivo de input nao encontrado: " + inputName);
        }

        Model model = parseFrontendLegacyInput(inputPath);
        if (model.nodes.empty() || model.elements.empty()) {
            throw std::runtime_error("Modelo vazio: sem nos ou sem elementos.");
        }

        std::unordered_map<int, int> idxByNode = nodeIndexMap(model.nodes);
        const int ndof = static_cast<int>(model.nodes.size()) * 3;

        std::vector<std::vector<double> > K(ndof, std::vector<double>(ndof, 0.0));
        std::vector<double> F(ndof, 0.0);

        for (size_t ii = 0; ii < model.nodes.size(); ++ii) {
            const Node& node = model.nodes[ii];
            std::unordered_map<int, std::array<double, 3> >::const_iterator it = model.nodalLoads.find(node.id);
            if (it == model.nodalLoads.end()) {
                continue;
            }
            const int base = 3 * idxByNode[node.id];
            F[base + 0] += it->second[0];
            F[base + 1] += it->second[1];
            F[base + 2] += it->second[2];
        }

        std::vector<Mat6> elemR(model.elements.size());

        for (size_t eIdx = 0; eIdx < model.elements.size(); ++eIdx) {
            Element& e = model.elements[eIdx];
            const Node& ni = model.nodes[idxByNode.at(e.ni)];
            const Node& nj = model.nodes[idxByNode.at(e.nj)];

            double L = 0.0;
            std::pair<double, double> cs = elementDirectionCosines(ni, nj, L);
            const double c = cs.first;
            const double s = cs.second;

            e.kLocal = buildLocalStiffnessEuler(e.E, e.A, e.I, L, e.releases);
            e.fFixedEndLocal = computeFixedEndLocal(e.w1, e.w2, L);

            Mat6 R = buildRotationMatrix(c, s);
            elemR[eIdx] = R;
            Mat6 Rt = transpose(R);
            Mat6 kGlobalElem = matMul(Rt, matMul(e.kLocal, R));

            std::array<int, 6> dofs = elementGlobalDofs(e, idxByNode);
            for (int a = 0; a < 6; ++a) {
                for (int b = 0; b < 6; ++b) {
                    K[dofs[a]][dofs[b]] += kGlobalElem[a][b];
                }
            }

            const Vec6 fEqGlobal = matVec(Rt, e.fFixedEndLocal);
            for (int a = 0; a < 6; ++a) {
                F[dofs[a]] -= fEqGlobal[a];
            }
        }

        std::vector<int> freeDofs;
        freeDofs.reserve(ndof);

        for (size_t ii = 0; ii < model.nodes.size(); ++ii) {
            const Node& node = model.nodes[ii];
            std::array<int, 3> r = {{0, 0, 0}};
            std::unordered_map<int, std::array<int, 3> >::const_iterator it = model.supports.find(node.id);
            if (it != model.supports.end()) {
                r = it->second;
            }
            int base = 3 * idxByNode[node.id];
            for (int d = 0; d < 3; ++d) {
                if (r[d] == 0) {
                    freeDofs.push_back(base + d);
                }
            }
        }

        std::vector<double> D(ndof, 0.0);
        if (!freeDofs.empty()) {
            std::vector<std::vector<double> > Kff(freeDofs.size(), std::vector<double>(freeDofs.size(), 0.0));
            std::vector<double> Ff(freeDofs.size(), 0.0);
            for (size_t i = 0; i < freeDofs.size(); ++i) {
                Ff[i] = F[freeDofs[i]];
                for (size_t j = 0; j < freeDofs.size(); ++j) {
                    Kff[i][j] = K[freeDofs[i]][freeDofs[j]];
                }
            }
            std::vector<double> Df = solveLinearSystem(Kff, Ff);
            for (size_t i = 0; i < freeDofs.size(); ++i) {
                D[freeDofs[i]] = Df[i];
            }
        }

        std::vector<EndForces> efforts;
        efforts.reserve(model.elements.size());
        for (size_t eIdx = 0; eIdx < model.elements.size(); ++eIdx) {
            efforts.push_back(computeElementEndForces(model.elements[eIdx], idxByNode, D, elemR[eIdx]));
        }

        const std::string inputFileName = basenameOf(inputPath);
        const std::string outName = "out" + capFirst(inputFileName);
        std::string inputDir = dirnameOf(inputPath);
        std::string parentDir = dirnameOf(inputDir);
        std::string outDir = pathJoin(parentDir, "OutputStructures");
        if (outDir.empty()) {
            outDir = "..\\OutputStructures";
        }
        ensureDir(outDir);
        const std::string outPath = pathJoin(outDir, outName);

        std::ofstream out(outPath.c_str());
        if (!out.is_open()) {
            throw std::runtime_error("Nao foi possivel escrever output: " + outPath);
        }

        out << std::fixed << std::setprecision(10);
        out << "Global Displacement Matrix\n";
        for (int k = 0; k < ndof; ++k) {
            out << std::setw(6) << (k + 1) << " " << D[k] << "\n";
        }
        out << "\n";

        for (size_t eIdx = 0; eIdx < model.elements.size(); ++eIdx) {
            const Element& e = model.elements[eIdx];
            const EndForces& ef = efforts[eIdx];
            out << "ELEMENT " << e.id << "\n";
            out << "Vector Ed - Strength Materials\n";
            out << std::setw(6) << 1 << " " << ef.N1 << "\n";
            out << std::setw(6) << 2 << " " << ef.V1 << "\n";
            out << std::setw(6) << 3 << " " << ef.M1 << "\n";
            out << std::setw(6) << 4 << " " << ef.N2 << "\n";
            out << std::setw(6) << 5 << " " << ef.V2 << "\n";
            out << std::setw(6) << 6 << " " << ef.M2 << "\n\n";
        }

        std::cout << "Analise concluida (DSM).\n";
        std::cout << "Input:  " << inputPath << "\n";
        std::cout << "Output: " << outPath << "\n";
        std::cout << "Elementos processados: " << model.elements.size() << "\n";
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "Erro: " << ex.what() << "\n";
        return 1;
    }
}

