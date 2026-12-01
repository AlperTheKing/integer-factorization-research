/* Input-specific perfect-list control. Buffers remain owned by the measuring process. */
typedef struct { uint64_t a[2], b[2], c[2]; uint32_t offset, count; } grid_poly;
typedef struct { uint16_t pos; uint8_t raw, score; } grid_hit;
typedef struct { uint64_t n[4]; uint32_t polys, hits; } grid_file;
_Static_assert(sizeof(grid_poly)==56 && sizeof(grid_hit)==4 && sizeof(grid_file)==40,"unexpected host ABI");
static const grid_file *replay_cases[8];
static const grid_file *replay_current;
static uint32_t replay_index;
static uint8_t replay_scores[255];

int replay_load(unsigned slot, const void *data, size_t size) {
    if (slot>=8 || size<sizeof(grid_file)) return 0;
    const grid_file *f=data;
    size_t needed=sizeof(*f)+(size_t)f->polys*sizeof(grid_poly)+(size_t)f->hits*sizeof(grid_hit);
    if (size!=needed || !f->polys) return 0;
    replay_cases[slot]=f;
    return 1;
}

static void replay_begin(u256 n) {
    replay_index=0;
    for (unsigned i=0;i<8;++i) {
        if (replay_cases[i] && !memcmp(n.w,replay_cases[i]->n,sizeof(n.w))) {
            replay_current=replay_cases[i];
            return;
        }
    }
    abort();
}

static int replay_poly(u128 a, i128 b, i128 c, uint32_t width, uint32_t *positions, const uint8_t *paint) {
    if (replay_index>=replay_current->polys) abort();
    const grid_poly *all=(const grid_poly *)(replay_current+1);
    const grid_poly *poly=&all[replay_index++];
    if (memcmp(poly->a,&a,16) || memcmp(poly->b,&b,16) || memcmp(poly->c,&c,16)) abort();
    if (poly->count>255 || poly->offset>replay_current->hits ||
        poly->count>replay_current->hits-poly->offset) abort();
    const grid_hit *hits=((const grid_hit *)(all+replay_current->polys))+poly->offset;
    for (uint32_t i=0;i<poly->count;++i) {
        if (hits[i].pos>=width || (i && hits[i-1].pos>=hits[i].pos)) abort();
        if (paint && paint[hits[i].pos]!=hits[i].raw) abort();
        positions[i]=hits[i].pos;
        replay_scores[i]=hits[i].score;
    }
    return (int)poly->count;
}
