#include "tiles.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Frozen random inputs for seed 731. Bit 5*y+x flips pixel (x,y).
   Each epoch indexes the original eight training rows. */
const Scene manifest[18] = {
    {"u1","t1","g1",TRAIN,"AB",NULL,3, {0x1000000,0x0000008}},
    {"u2","t2","g2",TRAIN,"BA",NULL,3, {0x0280000,0x0120000}},
    {"u3","t3","g3",TRAIN,"A.",NULL,3, {0x0200001,0x0001100}},
    {"u4","t4","g4",TRAIN,".B",NULL,3, {0x0080000,0x0000400}},
    {"u5","t5","g5",TRAIN,"BA",NULL,3, {0x0600100,0x0090020}},
    {"u6","t6","g6",TRAIN,"..",NULL,3, {0x1080008,0x1028000}},
    {"u7","t7","g7",TRAIN,"B.","A.",3, {0x0000208,0x0201000}},
    {"u8","t8","g8",TRAIN,"BA","AA",3, {0x00008d0,0x0180018}},
    {"v1","s1","k1",EVAL,"AB",NULL,3, {0x0000004,0x0008000}},
    {"v2","s2","k2",EVAL,"BA",NULL,3, {0x1000a40,0x1008220}},
    {"v3","s3","k3",EVAL,"A.",NULL,3, {0x0210122,0x0b08800}},
    {"v4","s4","k4",EVAL,".B",NULL,3, {0x0c14084,0x0402d40}},
    {"v5","s5","k5",EVAL,"BA",NULL,3, {0x060820d,0x06100c5}},
    {"v6","s6","k6",EVAL,"..",NULL,3, {0x014d00a,0x0930481}},
    {"v7","s7","k7",EVAL,"AB",NULL,1, {0x0405a54,0x1b200a4}},
    {"v8","s8","k8",EVAL,"BA",NULL,2, {0x002e217,0x0913630}},
    {"v9","s9","k9",EVAL,"AB",NULL,3, {0x16421a3,0x009c1cb}},
    {"v10","s10","k10",EVAL,"..",NULL,3, {0x037a920,0x06a6348}},
};

const Model initial = {{
    {
        0.022200626931639683, 0.019839954030374668, 0.03959558294294986, 0.04579139955743779,
        0.049665448787243924, -0.049532297709946695, -0.005725776329092082, 0.018411821693685687,
        0.0009321275222039377, 0.008514197367829636, 0.002575566531495002, 0.004916954239929647,
        -0.022262150967192074, 0.03810728723010802, 0.01357048300671694, -0.009806316335916929,
        0.04257471446756249, 0.031784757143540815, 0.03585898966457311, -0.024082470814763335,
        -0.01616213288173584, 0.037024394923969556, 0.028051828502441048, -0.007960010123193459,
        0.029742490127780116, 0.006437780615319022,
    },
    {
        0.03738759467064391, -0.01914747663393529, -0.023583099753571302, -0.004277854960349561,
        -0.04493201072325303, -0.014572608202161517, -0.04036393552601241, -0.02823075784625925,
        0.0012513148058861945, -0.044579991155296164, -0.018567732179414778, 0.014603719357348971,
        0.019772023072537573, 0.02784394537445614, -0.01851974827965469, 0.042704714020467965,
        -0.02290536707869232, 0.010240730704258773, 0.026381738704315913, -0.004269667250723953,
        -0.0014449404823663053, -0.0320266468158578, 0.01772330648317051, 0.023862871650368503,
        0.04592073779812654, -0.0347776524933326,
    },
}};

static const int order[7][8] = {
    {3,2,7,6,0,4,5,1},
    {3,1,5,7,6,0,4,2},
    {5,2,1,0,7,3,4,6},
    {3,5,2,6,0,1,4,7},
    {5,7,3,1,6,4,2,0},
    {0,1,2,6,7,5,3,4},
    {4,7,6,1,3,2,5,0},
};

static bool recipe(const char *s)
{
    return s && strlen(s) == 2 && strspn(s, "AB.") == 2;
}

const char *audit(const Scene rows[18])
{
    for (int i = 0; i < 18; ++i) {
        const Scene *s = &rows[i];
        if (!s->id || !*s->id || !s->source || !*s->source || !s->scene || !*s->scene)
            return "missing lineage";
        if (s->split != (i < 8 ? TRAIN : EVAL)) return "unexpected split or order";
        if (s->split == TRAIN && s->reviewed != 3) return "training review incomplete";
        if (s->split == EVAL && s->replace) return "evaluation must be frozen";
        if (!recipe(s->tiles) || (s->replace && !recipe(s->replace))) return "invalid recipe";
        for (int j = 0; j < i; ++j) {
            if (!strcmp(s->id, rows[j].id)) return "duplicate ID";
            if (s->split == rows[j].split) continue;
            if (!strcmp(s->scene, rows[j].scene)) return "scene leakage";
            if (!strcmp(s->source, rows[j].source)) return "source leakage";
        }
    }
    return NULL;
}

static void render(char shape, uint32_t flips, int x[26])
{
    for (int i = 0; i < 25; ++i) {
        int row = i / 5, col = i % 5;
        bool lit = (shape == 'A' && (row == 2 || col == 2)) ||
                   (shape == 'B' && (row == col || row + col == 4));
        x[i] = lit ^ ((flips >> i) & 1u);
    }
    x[25] = 1;
}

static double probability(const double w[26], const int x[26])
{
    double z = 0;
    for (int i = 0; i < 26; ++i) z += w[i] * x[i];
    return 1 / (1 + exp(-z));
}

Model fit(const Scene rows[18], bool remix)
{
    Model m = initial;
    for (int epoch = 0; epoch < 7; ++epoch) {
        for (int t = 0; t < 8; ++t) {
            const Scene *s = &rows[order[epoch][t]];
            const char *tiles = remix && s->replace ? s->replace : s->tiles;
            for (int side = 0; side < 2; ++side) {
                int x[26];
                render(tiles[side], s->flips[side], x);
                for (int c = 0; c < 2; ++c) {
                    double *w = m.w[c];
                    double e = (tiles[side] == 'A'+c) - probability(w,x);
                    for (int j = 0; j < 26; ++j) w[j] += .08 * e * x[j];
                }
            }
        }
    }
    return m;
}

void predict(const Scene eval[10], const Model *m, Prediction out[10])
{
    for (int i = 0; i < 10; ++i) {
        out[i].id = eval[i].id;
        for (int side = 0; side < 2; ++side) {
            int x[26];
            render(eval[i].tiles[side], eval[i].flips[side], x);
            for (int c = 0; c < 2; ++c)
                out[i].score[side][c] = probability(m->w[c],x);
        }
    }
}

typedef struct { double score; const char *id; int side; bool hit; } Window;

static int rank(const void *left, const void *right)
{
    const Window *a = left, *b = right;
    if (a->score != b->score) return a->score > b->score ? -1 : 1;
    int by_id = strcmp(a->id,b->id);
    return by_id ? by_id : a->side - b->side;
}

bool evaluate(const Scene eval[10], const Prediction pred[10], int cls, Metrics *out)
{
    Window list[20];
    int n = 0, hits = 0;
    *out = (Metrics){0};
    if (cls < 0 || cls > 1) return false;
    for (int i = 0; i < 10; ++i) {
        if (!pred[i].id || strcmp(eval[i].id,pred[i].id)) return false;
        if (!(eval[i].reviewed & (1u << cls))) continue;
        ++out->reviewed;
        for (int side = 0; side < 2; ++side) {
            /* Exactly one proposal per disjoint tile and class. IoU is 1 or 0. */
            bool hit = eval[i].tiles[side] == 'A'+cls;
            double score = pred[i].score[side][cls];
            if (!isfinite(score)) return false;
            list[n++] = (Window){score, eval[i].id, side, hit};
            out->positives += hit;
        }
    }
    qsort(list,n,sizeof *list,rank);
    double sum = 0;
    for (int i = 0; i < n; ++i) {
        if (list[i].hit) sum += (double)++hits / (i+1);
        if (list[i].score >= .65) {
            out->tp += list[i].hit;
            out->fp += !list[i].hit;
        }
    }
    out->fn = out->positives - out->tp;
    out->ap = out->positives ? sum / out->positives : NAN;
    return true;
}

#ifndef LAB_NO_MAIN
int main(int argc, char **argv)
{
    if (argc > 2 || (argc == 2 && strcmp(argv[1],"--fault"))) return 2;
    Scene rows[18];
    memcpy(rows,manifest,sizeof rows);
    if (argc == 2) rows[17].scene = rows[0].scene;
    const char *why = audit(rows);
    if (why) { puts(why); return 1; }
    const Scene *eval = rows+8;
    for (int i = 0; i < 10; ++i)
        for (int c = 0; c < 2; ++c)
            if (!(eval[i].reviewed & (1u << c))) printf("%c excluded %s\n",'A'+c,eval[i].id);

    Model models[] = {initial, fit(rows,false), fit(rows,true)};
    const char *names[] = {"initial","base","remix"};
    Prediction p[3][10];
    Metrics results[3][2];
    for (int m = 0; m < 3; ++m) {
        predict(eval,&models[m],p[m]);
        for (int c = 0; c < 2; ++c) {
            if (!evaluate(eval,p[m],c,&results[m][c])) {
                puts("invalid or misaligned output");
                return 1;
            }
        }
    }
    puts("frame class left truth base remix");
    for (int i = 0; i < 10; ++i)
        for (int j = 0; j < 2; ++j)
            for (int c = 0; c < 2; ++c)
                if (eval[i].reviewed & (1u << c))
                    printf("%s %c %d %d %.6f %.6f\n",eval[i].id,'A'+c,5*j,
                           eval[i].tiles[j] == 'A'+c,p[1][i].score[j][c],p[2][i].score[j][c]);

    puts("run class reviewed positives AP TP FP FN");
    for (int m = 0; m < 3; ++m) {
        for (int c = 0; c < 2; ++c) {
            Metrics r = results[m][c];
            if (!r.positives) { puts("AP unavailable"); return 1; }
            printf("%s %c %d %d %.6f %d %d %d\n",names[m],'A'+c,
                   r.reviewed,r.positives,r.ap,r.tp,r.fp,r.fn);
        }
    }
    return 0;
}
#endif
