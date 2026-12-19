// From the repository root use python3 -B tools/verify_routes.py.
// Needs library.txt and routes.dat in the temporary working directory.
// Reproducible lower bound by two ports. Independently test three concrete
// layouts, then run a Cartesian BFS of every assembled example.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <string>
#include <utility>
#include <vector>
using namespace std;
using Point=pair<int,int>;
using Points=vector<Point>;

Point transform(int i,int j,int s){
    if(s&1)i=-i;
    if(s&2)j=-j;
    if(s&4)swap(i,j);
    return {i,j};
}
Points targets(){
    Points v;
    for(int i=-98;i<=98;i+=28)for(int j=-70;j<=70;j+=20)v.push_back({i,j});
    return v;
}
const Points goals=targets();
Points decode(int w,int b,int c,const string& hex){
    int t=0;
    Points v;
    for(int i=w-1;i>0;i--)for(int j=c-1;j> -b;j--){
        if((i+j)%2)continue;
        assert(t/4<int(hex.size()));
        char ch=hex[hex.size()-1-t/4];
        int d=ch<='9'?ch-'0':ch-'a'+10;
        assert(0<=d&&d<16);
        if(d>>(t%4)&1)v.emplace_back(i,j);
        ++t;
    }
    assert((t+3)/4==int(hex.size()));
    return v;
}

// Relative positions forbidden to a spine point, for each of the eight
// orientations. A gate itself is the single permitted contact.
struct Forbidden {
    int cell[101][101]={};
    explicit Forbidden(const Points& v) {
        for(auto [x,y]:v)for(int s=0;s<8;s++){
            auto [i,j]=transform(x,y,s);
            assert(abs(i)<50 && abs(j)<50);
            cell[i+50][j+50]|=1<<s;
            for(int a:{1,-1})for(int b:{1,-1})cell[i+a+50][j+b+50]|=1<<s;
        }
        cell[50][50]=0;
    }
    int get(int i,int j) const{
        return abs(i)>50||abs(j)>50?0:cell[i+50][j+50];
    }
};

// Lower certificate. Test every possible orientation at (42,10) and (70,30).
// Ignore all other modules and allow the two unknown paths to intersect.
int relaxed(const Forbidden& mask,int h){
    int free0=255,free1=255;
    auto test=[&](int i,int j){
        free0&=~mask.get(i-42*h,j-10*h);
        free1&=~mask.get(i-70*h,j-30*h);
    };
    for(int t=0;t<=70*h;++t)test(28*h+t,t);
    for(int t=0;t<=16*h;++t)test(68*h+t,40*h-t);
    for(int t=0;t<=14*h;++t)test(84*h-t,24*h-t);
    for(int t=0;t<=10*h;++t)test(80*h-t,20*h+t);
    if(!free0||!free1)return 0;
    int allowed=0;
    int edge[2][80][30][2]={};
    for(int i=32;i<80;i++)for(int j=i%2;j<30;j+=2)for(int b=0;b<2;b++){
        for(int t=0;t<=h;++t){
            int x=i*h+t*(2*b-1),y=j*h+t;
            edge[0][i][j][b]|=mask.get(x-42*h,y-10*h);
            edge[1][i][j][b]|=mask.get(x-70*h,y-30*h);
        }
    }
    for(int o=1;o<=128;o*=2)if(free0&o)
    for(int p=1;p<=128;p*=2)if(free1&p){
        // Bit 1 reaches (58,30), bit 2 reaches (42,10).
        int reach[31][82]={};
        reach[30][58]=1;
        reach[10][42]=2;
        for(int j=29;j>=0;--j)for(int i=32+j%2;i<=min(52+j,88-j);i+=2){
            if(j<=28&&i<32+j)continue;
            for(int b=0;b<2;b++){
                if((edge[0][i][j][b]&o)||(edge[1][i][j][b]&p))continue;
                reach[j][i]|=reach[j+1][i+2*b-1];
            }
        }
        for(int u=32;u<=52;u+=2)if(reach[0][u]==3)allowed|=1<<((u-32)/2);
    }
    return allowed;
}

// In every minimum tree the final 70 steps to (98,70) are in
// Cartesian direction +x. The other three corners follow by symmetry.
struct Corner {
    int minimum=1000;
    int reach[4][8]={};
    explicit Corner(const Points& v){
        for(int s=0;s<8;++s){
            bool possible=true;
            for(auto [a,b]:v){
                auto [i,j]=transform(a,b,s);
                int x=(i+j)/2,y=(i-j)/2;
                assert(abs(x)<69 && abs(y)<69);
                // The whole body has bounded support. The incoming ray is
                // already at least 70 cells long, for every integer scale.
                if(x<0 && abs(y)<=1)possible=false;
                reach[0][s]=max(reach[0][s], x);
                reach[1][s]=max(reach[1][s], y);
                reach[2][s]=max(reach[2][s],-y);
                reach[3][s]=max(reach[3][s],-x);
            }
            if(possible)minimum=min(minimum,reach[0][s]);
        }
        assert(minimum<1000);
    }
};

struct Route {
    int u,b;
    set<Point> spine;
    vector<Points> expanded;
    vector<vector<Points>> local;
    void load(ifstream& in,int maxh){
        int n;
        in>>u>>b>>n;
        assert(in && n==1349);
        for(int k=0;k<n;++k){
            int i,j;in>>i>>j;
            spine.insert({i,j});
        }
        expanded.resize(maxh+1);
        local.resize(maxh+1);
        for(int h=1;h<=maxh;++h){
            auto &v=expanded[h];
            for(auto [i,j]:spine){
                v.emplace_back(i*h,j*h);
                for(int s:{-1,1})if(spine.count({i+1,j+s}))
                    for(int t=1;t<h;++t)v.emplace_back(i*h+t,j*h+t*s);
            }
            assert(v.size()==size_t(1348*h+1));
            for(auto [i,j]:goals){
                Points near;
                for(auto [x,y]:v)if(abs(x-i*h)<=50&&abs(y-j*h)<=50)
                    near.emplace_back(x-i*h,y-j*h);
                local[h].push_back(move(near));
            }
        }
    }
    // Constructive test using only the neighbourhood of each gate.
    string assign(const Forbidden& m,int h,const Corner& corner) const {
        string out;
        for(const auto &near:local[h]){
            int good=255;
            for(auto [x,y]:near)good&=~m.get(x,y);
            if(!good)return {};
            int best=__builtin_ctz(good);
            auto [i,j]=goals[out.size()];
            if(abs(i)==98 && abs(j)==70){
                int a=(i<0)*2+(j<0);
                for(int t=0;t<8;++t)if((good>>t&1) && corner.reach[a][t]<corner.reach[a][best])best=t;
            }
            out+=char('0'+best);
        }
        return out;
    }
};

// Fresh Cartesian grid. Check cross-contacts directly; do not reuse the
// relative-position table. All grid neighbours, not just drawn edges, count.
constexpr int N=3500, origin=N/2*N+N/2;
int label[N*N];
const int dir[4]={-N,-1,1,N};
int indexof(int i,int j){
    assert((i+j)%2==0);
    int x=(i+j)/2,y=(i-j)/2;
    assert(abs(x)<N/2-1&&abs(y)<N/2-1);
    return origin+x+N*y;
}
struct Stats {int D,F,peak,w,h;};
Stats audit(const Points& spine,int h,const Points& v,const string& order){
    static vector<int> placed,q;
    int x0=N,x1=0,y0=N,y1=0;
    auto add=[&](int z){
        assert(!label[z]);
        label[z]=-1;
        placed.push_back(z);
        x0=min(x0,z%N);x1=max(x1,z%N);
        y0=min(y0,z/N);y1=max(y1,z/N);
    };
    for(auto [i,j]:spine)add(indexof(i,j));
    for(int k=0;k<int(order.size());k++){
        auto [i,j]=goals[k];
        int gate=indexof(i*h,j*h);
        assert(label[gate]);
        for(auto [x,y]:v){
            auto [a,b]=transform(x,y,order[k]-'0');
            int z=indexof(i*h+a,j*h+b);
            for(int d:dir)assert(z+d==gate||!label[z+d]);
        }
        for(auto [x,y]:v){
            auto [a,b]=transform(x,y,order[k]-'0');
            add(indexof(i*h+a,j*h+b));
        }
    }
    assert(label[origin]);
    label[origin]=1;
    q.push_back(origin);
    int len=0,peak=0,F=0;
    for(size_t i=0;i<q.size();i++){
        int z=q[i];
        if(label[z]>len){len=label[z];F=0;}
        peak=max(peak,++F);
        for(int d:dir)if(label[z+d]==-1){
            label[z+d]=label[z]+1;
            q.push_back(z+d);
        }
    }
    assert(placed.size()==q.size());
    if(!order.empty())for(auto [i,j]:goals)
        assert(label[indexof(i*h,j*h)]==98*h+1);
    for(int z:placed)label[z]=0;
    placed.clear();q.clear();
    return {len-1,F,peak,x1-x0+1,y1-y0+1};
}

int main(){
#ifdef NDEBUG
    cerr<<"Use assertions.\n";return 1;
#endif
    ifstream fin("library.txt"),path("routes.dat");
    ofstream out("results.csv");
    assert(fin && path && out);
    Route r[3];
    for(int i=0;i<3;++i)r[i].load(path,i?9:19);
    assert(r[1].u==44 && r[2].u==46 && r[1].b==60 && r[2].b==60);
    out<<"line,D,F,h,u,b,width,height,old_h,old_width,old_height,orientations,old_orientations,relaxed_mask\n";
    int w,b,c,n=0,smaller=0,trials=0;
    map<int,int> counts,allowedCounts;
    map<Point,int> shapes;
    long long topF=0,topArea=1; vector<int> tops;
    string hex;
    while(fin>>w>>b>>c>>hex){
        ++n;
        Points v=decode(w,b,c,hex);
        Points alone=v;alone.emplace_back(0,0);
        Stats s=audit(alone,1,{},"");
        assert(s.peak==s.F && s.F>4);
        Forbidden mask(v);
        Corner corner(v);
        int h=1;
        while(h<=9 && !relaxed(mask,h))++h;
        assert(h<=9);
        int allowed=relaxed(mask,h);
        if(n==1)assert(allowed==(1<<7));
        if(n==722)assert(allowed==(1<<6));
        if(n==1 || n==722)cout<<"line "<<n<<": scale "<<h<<" only u="<<(32+2*__builtin_ctz(allowed))<<endl;
        trials+=h-1;
        int j=1;string order;
        for(;j<=2;++j){
            order=r[j].assign(mask,h,corner);
            if(!order.empty())break;
        }
        assert(j<=2 && order.size()==64);
        int possible=0;
        for(int k=1;k<=2;k++){
            auto seq=r[k].assign(mask,h,corner);
            if(!seq.empty()){
                possible|=1<<((r[k].u-32)/2);
                if(k!=j) {
                    Stats other=audit(r[k].expanded[h],h,v,seq);
                    assert(other.D==98*h+s.D && other.F==64*s.F && other.peak==other.F);
                    assert(other.w==168*h+1+2*corner.minimum && other.h==other.w);
                }
            }
        }
        assert(possible==(allowed&192));
        ++allowedCounts[possible];
        int old=1;string prev;
        for(;old<=19;old++){
            prev=r[0].assign(mask,old,corner);
            if(!prev.empty())break;
        }
        assert(old<=19 && prev.size()==64);
        Stats a=audit(r[j].expanded[h],h,v,order);
        Stats z=audit(r[0].expanded[old],old,v,prev);
        assert(a.D==98*h+s.D && z.D==98*old+s.D && a.F==64*s.F && z.F==64*s.F);
        assert(a.peak==a.F && z.peak==z.F);
        int side=168*h+1+2*corner.minimum;
        int prevSide=168*old+1+2*corner.minimum;
        if(a.w!=side || a.h!=side || z.w!=prevSide || z.h!=prevSide){
            cerr<<"unmatched area at "<<n<<" "<<side<<" "<<a.w<<" "<<a.h<<" "<<prevSide<<" "<<z.w<<" "<<z.h<<endl;
            return 1;
        }
        long long area=1LL*side*side;
        if(a.F*topArea>topF*area){topF=a.F;topArea=area;tops.clear();}
        if(a.F*topArea==topF*area)tops.push_back(n);
        if(h<old)++smaller;
        ++counts[h];++shapes[Point(r[j].u,r[j].b)];
        out<<n<<','<<s.D<<','<<s.F<<','<<h<<','<<r[j].u<<','<<r[j].b<<','<<a.w<<','<<a.h
           <<','<<old<<','<<z.w<<','<<z.h<<','<<order<<','<<prev<<','<<allowed<<'\n';
        if(n==222)cout<<"line 222: "<<s.F<<" x 64 = "<<a.F<<", scale "<<old<<" -> "<<h
                     <<", size "<<z.h<<" x "<<z.w<<" -> "<<a.h<<" x "<<a.w<<endl;
    }
    assert(n==4371 && smaller==4371 && out.good());
    cout<<"library rows "<<n<<", excluded smaller scales "<<trials
        <<", actual joined BFS runs "<<2*n+allowedCounts[192]<<", improved over (52,62) "<<smaller<<"\n";
    cout<<"best exact density "<<topF<<"/"<<topArea<<", rows";
    for(int line:tops)cout<<" "<<line;
    cout<<"\n";
    for(auto [h,num]:counts)cout<<"scale "<<h<<": "<<num<<"\n";
    for(auto [k,num]:allowedCounts)cout<<"optimal mask (64=u44,128=u46) "<<k<<": "<<num<<"\n";
    for(auto [z,num]:shapes)cout<<"u="<<z.first<<" b="<<z.second<<": "<<num<<"\n";
}
