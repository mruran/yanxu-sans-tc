#include <hb.h>
#include <hb-ot.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { unsigned cp, vs; } Sample;
typedef struct { hb_font_t *font; hb_buffer_t *buf; } Engine;

static Engine open_font(const char *path) {
    hb_blob_t *blob = hb_blob_create_from_file_or_fail(path);
    if (!blob) { fprintf(stderr,"Cannot open %s\n",path); exit(2); }
    hb_face_t *face = hb_face_create(blob,0);
    Engine e = { hb_font_create(face), hb_buffer_create() };
    hb_ot_font_set_funcs(e.font);
    hb_face_destroy(face);
    hb_blob_destroy(blob);
    return e;
}

static void shape(Engine e, Sample s, hb_direction_t direction) {
    hb_codepoint_t text[] = {s.cp,s.vs};
    int n=s.vs?2:1;
    hb_buffer_reset(e.buf);
    hb_buffer_add_codepoints(e.buf,text,n,0,n);
    hb_buffer_set_direction(e.buf,direction);
    hb_buffer_set_language(e.buf,hb_language_from_string("zh-TW",-1));
    hb_buffer_guess_segment_properties(e.buf);
    hb_shape(e.font,e.buf,NULL,0);
}

static int equal(Engine a, Engine b) {
    unsigned n=hb_buffer_get_length(a.buf);
    if(n!=hb_buffer_get_length(b.buf)) return 0;
    hb_glyph_info_t *x=hb_buffer_get_glyph_infos(a.buf,NULL), *y=hb_buffer_get_glyph_infos(b.buf,NULL);
    hb_glyph_position_t *p=hb_buffer_get_glyph_positions(a.buf,NULL), *q=hb_buffer_get_glyph_positions(b.buf,NULL);
    for(unsigned i=0;i<n;i++) {
        if(x[i].codepoint!=y[i].codepoint || x[i].cluster!=y[i].cluster ||
           p[i].x_advance!=q[i].x_advance || p[i].y_advance!=q[i].y_advance ||
           p[i].x_offset!=q[i].x_offset || p[i].y_offset!=q[i].y_offset) return 0;
    }
    return 1;
}

static void detail(Engine e) {
    unsigned n=hb_buffer_get_length(e.buf);
    hb_glyph_info_t *g=hb_buffer_get_glyph_infos(e.buf,NULL);
    hb_glyph_position_t *p=hb_buffer_get_glyph_positions(e.buf,NULL);
    for(unsigned i=0;i<n;i++) fprintf(stderr," [%u,%u,%d,%d,%d,%d]",g[i].codepoint,g[i].cluster,
        p[i].x_advance,p[i].y_advance,p[i].x_offset,p[i].y_offset);
}

int main(int argc,char **argv) {
    if(argc!=4) return 2;
    Engine a=open_font(argv[1]),b=open_font(argv[2]);
    FILE *list=fopen(argv[3],"r");
    if(!list) return 2;
    Sample *samples=calloc(50000,sizeof(*samples));
    if(!samples) return 2;
    unsigned count=0;
    while(count<50000 && fscanf(list,"%u %u",&samples[count].cp,&samples[count].vs)==2) count++;
    fclose(list);
    if(count!=46847+38) return 2;
    const int axes[][3]={{200,100,0},{200,75,0},{200,125,0},{900,100,0},{200,100,500},{900,125,500},{700,80,50}};
    unsigned total_fail=0;
    printf("HarfBuzz %s; metrics in font units (1000/em)\nwght,wdth,IDSP,direction,singles,uvs,glyph_outputs,nominal_missing,notdef,shaping_differences\n",hb_version_string());
    for(size_t k=0;k<sizeof(axes)/sizeof(axes[0]);k++) {
        hb_variation_t vars[]={{HB_TAG('w','g','h','t'),axes[k][0]},{HB_TAG('w','d','t','h'),axes[k][1]},
                               {HB_TAG('I','D','S','P'),axes[k][2]}};
        hb_font_set_variations(a.font,vars,3); hb_font_set_variations(b.font,vars,3);
        for(int vert=0;vert<2;vert++) {
            unsigned diff=0,zero=0,missing=0,outputs=0;
            for(unsigned i=0;i<count;i++) {
                Sample s=samples[i];
                hb_codepoint_t nominal=0;
                int mapped=s.vs?hb_font_get_variation_glyph(b.font,s.cp,s.vs,&nominal):hb_font_get_nominal_glyph(b.font,s.cp,&nominal);
                shape(a,s,vert?HB_DIRECTION_TTB:HB_DIRECTION_LTR);
                shape(b,s,vert?HB_DIRECTION_TTB:HB_DIRECTION_LTR);
                unsigned n; hb_glyph_info_t *g=hb_buffer_get_glyph_infos(b.buf,&n);
                int notdef=0;
                for(unsigned j=0;j<n;j++) if(!g[j].codepoint) notdef=1;
                int changed=!equal(a,b);
                outputs+=n; diff+=changed; zero+=notdef; missing+=!mapped || !nominal;
                if(changed || notdef || !mapped || !nominal) {
                    fprintf(stderr,"U+%04X VS=%X dir=%d axis_case=%zu nominal=%u source",s.cp,s.vs,vert,k,nominal);
                    detail(a); fprintf(stderr," candidate"); detail(b); fputc('\n',stderr);
                }
            }
            printf("%d,%d,%d,%s,46847,38,%u,%u,%u,%u\n",axes[k][0],axes[k][1],axes[k][2],
                   vert?"ttb":"ltr",outputs,missing,zero,diff);
            total_fail+=diff+missing+zero;
        }
    }
    free(samples); hb_buffer_destroy(a.buf); hb_buffer_destroy(b.buf); hb_font_destroy(a.font); hb_font_destroy(b.font);
    return total_fail?1:0;
}
