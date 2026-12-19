// g++ -O3 -std=c++17 sectors.cpp -o sectors && ./sectors
// Exact integer check of the finite part of README.md. No solver or external input.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <utility>
#include <vector>

using namespace std;
using Point = pair<int,int>;

// Two opposite sectors are identical up to reflection. Each table holds the
// full set of possible points on one of them, and all of its subsets.
struct Costs {
    vector<Point> points;
    vector<int16_t> c, f;
    int correction[2]={};

    int bit(int i,int j) const {
        auto it=find(points.begin(),points.end(),Point(i,j));
        assert(it!=points.end());
        return 1<<(it-points.begin());
    }

    // For the only exceptional side branches, verify all minimum abstract splits.
    void audit_six(int mask,int s,int fee) const {
        int a=bit(42,10)|bit(42,-10);
        int b=bit(70,10*s)|bit(70,30*s);
        int k=bit(98,10*s)|bit(98,30*s);
        int four=b|k;
        assert(mask==(a|four) && fee==40 && c[mask]==72 && c[four]==34);
        assert(c[a]==10 && c[b]==10 && c[k]==10);
        for(int x:{mask,four}) {
            int opt=0;
            for(int u=(x-1)&x;u>x/2;u=(u-1)&x) {
                if(c[u]+c[u^x]+(x==mask ? 28:14)<=c[x]+2){
                    ++opt;
                    assert(x==mask ? u==a || u==four : u==b || u==k);
                }
            }
            assert(opt==1);
        }
    }

    // If an optimal north partition has a group containing both signs,
    // its complement has cost >= f[complement]. Test every possible group,
    // including ties which could be recursively split in other ways.
    void no_mixed_group(int full) const {
        int tested=0;
        for(int mask=full;mask;mask=(mask-1)&full) {
            if(!(mask&2047) || !(mask>>11)) continue;
            int left=110,right=-110,low=110;
            for(int z=mask;z;z&=z-1) {
                auto [i,j]=points[__builtin_ctz(z)];
                left=min(left,i);right=max(right,i);low=min(low,j);
            }
            int fee=max(98+min(-left,right),70-low)/2;
            assert(fee+c[mask]+f[full^mask]>f[full]);
            ++tested;
        }
        cout<<"mixed groups excluded per north/south sector: "<<tested<<'\n';
    }

    // In the fastest optimum every directly attached group on the east
    // must coincide with one of these five blocks. Check all ties.
    void forced_groups(int full) const {
        vector<int> blocks={bit(42,10)|bit(42,-10)};
        for(int s:{-1,1}) {
            int a=bit(70,s*10)|bit(70,s*30), b=bit(98,s*10)|bit(98,s*30);
            int four=a|b;
            blocks.push_back(four);
            blocks.push_back(bit(98,s*50));
            assert(c[four]==34);
            for(int u=(four-1)&four;u>four/2;u=(u-1)&four)
                if(14+c[u]+c[u^four]==34) assert(u==a || u==b);
        }
        int seen=0;
        for(int x=full;x;x=(x-1)&full) {
            int left=110,low=110,high=-110;
            for(int z=x;z;z&=z-1) {
                auto [i,j]=points[__builtin_ctz(z)];
                left=min(left,i);low=min(low,j);high=max(high,j);
            }
            int fee=max(98-left,70+min(-low,high))/2;
            if(x==correction[0] || x==correction[1])fee+=3;
            int value=fee+c[x]+f[full^x];
            assert(value>=f[full]);
            if(value==f[full]){
                assert(find(blocks.begin(),blocks.end(),x)!=blocks.end());
                seen++;
            }
        }
        assert(seen==5);
        cout<<"east direct groups: all 4095 nonempty subsets checked, five possible"<<endl;
    }

    explicit Costs(bool top) {
        for(int s:{1,-1})
            for(int i=14;i<=98;i+=28)
                for(int j=-70;j<=70;j+=20) {
                    if(i==98 && abs(j)==70) continue;
                    if(top && j>=i-34) points.emplace_back(s*i,j);
                    if(!top && j>0 && j<=i+6) points.emplace_back(i,s*j);
                }
        assert(points.size()==(top?22:20));
        if(!top) for(int s:{1,-1}) {
            correction[s==1]=bit(42,10)|bit(42,-10)|bit(70,s*10)|bit(70,s*30)
                               |bit(98,s*10)|bit(98,s*30);
        }
        const int N=1<<points.size();
        c.resize(N); f.resize(N);
        for(int x=1;x<N;++x) {
            int left=110,right=-110,low=110,high=-110;
            for(int z=x;z;z&=z-1) {
                auto [i,j]=points[__builtin_ctz(z)];
                left=min(left,i); right=max(right,i);
                low=min(low,j); high=max(high,j);
            }
            int radius=max(right-left,high-low)/2;
            int fee=(top?max(98+min(-left,right),70-low)
                        :max(98-left,70+min(-low,high)))/2;
            int split=10000, forest=10000;
            // Of the two parts only one includes the highest bit.
            for(int a=(x-1)&x;a>x/2;a=(a-1)&x) {
                int b=x^a;
                split=min(split,c[a]+c[b]);
                forest=min(forest,f[a]+f[b]);
            }
            c[x]=radius?radius+split:0;
            if(x==correction[0] || x==correction[1]) {
                audit_six(x,x==correction[1]?1:-1,fee);
                fee+=3;
            }
            f[x]=min(forest,fee+c[x]);
            assert(0<=f[x] && f[x]<=22*98);
        }
        cout<<(top ? "north" : "east")<<" table: "<<N<<" masks"<<endl;
    }
};

struct Option {int up,down,side,cost,moved;};

int main() {
#ifdef NDEBUG
    cerr<<"Use assertions.\n";return 1;
#endif
    Costs N(true),E(false);
    // Reflect the lower and left sectors to use the same tables.
    // Choose the top and bottom suffixes on each positive column.
    vector<Option> choices;
    auto suffix=[&](int i) {
        vector<int> w={0};
        for(int j=70;i<98 && j>=i-34;j-=20)
            w.push_back(w.back()|N.bit(i,j));
        return w;
    };
    // On a single half collect all consistent assignments, column by column.
    choices.push_back({0,0,0,70,0});
    for(int i:{14,42,70,98}) {
        vector<Option> next;
        for(int u:suffix(i)) for(int d:suffix(i)) {
            bool valid=true;
            int mask=0, moved=0, q=70;
            for(int j=-70;j<=70;j+=20) {
                if(i==98 && abs(j)==70)continue;
                bool top= j>=i-34 && (u&N.bit(i,j));
                bool low=-j>=i-34 && (d&N.bit(i,-j));
                if(top && low){valid=false;break;}
                if(!top && !low) {
                    if(abs(j)>i+6){valid=false;break;}
                    mask|=E.bit(i,j);
                    q=max(q,(98-i+70+abs(j)+2)/2);
                } else if(i==42 && abs(j)==10) ++moved;
            }
            if(!valid)continue;
            for(auto old:choices)
                next.push_back({old.up|u,old.down|d,old.side|mask,max(old.cost,q),old.moved+moved});
        }
        choices.swap(next);
    }
    for(auto &w:choices) {
        // To enclose both central points, the right boundary must go from
        // (98,-70) to a height <= -12 at i=14, then >=12, then (98,70).
        const int pair14=E.bit(14,-10)|E.bit(14,10);
        if((w.side&pair14)==pair14) w.cost=max(w.cost,96);
        assert(w.cost<=98 && w.up<2048 && w.down<2048);
        w.cost+=E.f[w.side];
    }
    cout<<"single-half assignments: "<<choices.size()<<"\n";
    array<map<int,int>,5> hist;
    for(auto x:choices)for(auto y:choices) {
        int n=N.f[x.up|(y.up<<11)], s=N.f[x.down|(y.down<<11)];
        int score=x.cost+y.cost+n+s;
        ++hist[x.moved+y.moved][score];
    }
    long long count=0;
    for(int k=0;k<=4;++k) {
        auto it=hist[k].begin();
        cout<<"moved "<<k<<": minimum "<<it->first<<" ("<<it->second<<" ways)";
        if(++it!=hist[k].end()) cout<<", next "<<it->first;
        cout<<"\n";
        for(auto [value,num]:hist[k])count+=num;
    }
    cout<<"all pairs: "<<count<<"\n";
    assert(hist[0].begin()->first==1152);
    for(int k=1;k<=3;++k)assert(hist[k].begin()->first>=1100);
    assert(hist[4].begin()->first==1092);
    for(int k:{0,4}) {
        assert(hist[k].begin()->second==1);
        int north=0,east=0;
        for(int i=14;i<=98;i+=28)for(int j=10;j<=70;j+=20){
            if(i==98 && j==70)continue;
            if(i<28+j || (i==42 && j==10 && k==4))
                north|=N.bit(i,j)|N.bit(-i,j);
            else east|=E.bit(i,j)|E.bit(i,-j);
        }
        assert(2*N.f[north]+2*E.f[east]+140==hist[k].begin()->first);
        int half=north&2047, match=0;
        for(auto w:choices) if(w.up==half && w.down==half && w.side==east
              && w.moved==k/2 && w.cost==70+E.f[east]) ++match;
        assert(match==1);
        cout<<"moved "<<k<<": N="<<N.f[north]<<" E="<<E.f[east]<<'\n';
        N.no_mixed_group(north);
        if(k==0) E.forced_groups(east);
    }
    for(int D=98;D<=106;D+=2){
        int best=1+D+98+hist[0].begin()->first;
        if(D==106)for(int k=1;k<=4;++k)
            best=min(best,1+D+(k==4?106:98)+hist[k].begin()->first);
        cout<<"D="<<D<<": lower bound "<<best<<"\n";
        assert(best==(D<106?1251+D:1305));
    }
}
