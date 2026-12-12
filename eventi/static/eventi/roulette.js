const roulette = (() => {
    const get = id => document.getElementById(id);
    const table = get("layout");
    const reds = new Set([1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36]);
    const wheel = [0,32,15,19,4,21,2,25,17,34,6,27,13,36,11,30,8,23,10,5,24,16,33,1,20,14,31,9,22,18,29,7,28,12,35,3,26];
    const colour = n => !n ? "green" : reds.has(n) ? "red" : "black";
    const colours = {green:"#21815a", red:"#a73a35", black:"#202927"};
    const ctx = get("wheel").getContext("2d");
    ctx.translate(180,180);
    const step = 2*Math.PI/37;
    wheel.forEach((n,i) => {
        ctx.save();
        ctx.rotate(i*step);
        ctx.beginPath();
        ctx.moveTo(0,0);
        ctx.arc(0,0,168,-Math.PI/2-step/2,-Math.PI/2+step/2);
        ctx.closePath();
        ctx.fillStyle=colours[colour(n)];
        ctx.fill(); ctx.strokeStyle="#c6a674"; ctx.stroke();
        ctx.fillStyle="#fff6de"; ctx.font="bold 17px Georgia"; ctx.textAlign="center";
        ctx.fillText(n,0,-141); ctx.restore();
    });
    for (const [radius,fill] of [[115,"#b58f53"],[109,"#563226"],[72,"#774f34"],[27,"#bc975b"],[12,"#f1deb1"]]) {
        ctx.beginPath(); ctx.arc(0,0,radius,0,2*Math.PI); ctx.fillStyle=fill; ctx.fill();
    }
    const modes = {"Straight up":"Select a number or an outside bet.",Split:"Select the line between two numbers.",Street:"Select a three-number row.",Corner:"Select the intersection of four numbers.","Six line":"Select two adjacent rows.", "Zero combinations":"Select a trio or the first four numbers."};
    for (const mode of Object.keys(modes)) get("mode").add(new Option(mode,mode));
    let chip=10, balance=0, angle=0, placements=[];
    const total = () => placements.reduce((sum,p)=>sum+p.amount,0);
    const positions=[];
    function position(label, numbers, x, y, width, height, style, mode="") {
        const button=document.createElement("button");
        button.type="button"; button.className="spot "+style;
        Object.assign(button.style,{left:x/14*100+"%",top:y/5*100+"%",width:width/14*100+"%",height:height/5*100+"%"});
        const name = mode ? mode+" "+numbers.join("/") : label;
        const description=name+" · pays "+(36/numbers.length-1)+":1";
        button.title=description; button.setAttribute("aria-label",description); button.textContent=label;
        const bet={button,name,numbers,mode};
        button.onclick=()=>{
            if(busy || chip+total()>balance) { if(!busy) get("outcome").textContent="Choose a smaller chip or undo a bet."; return; }
            placements.push({bet,amount:chip}); refresh();
        };
        positions.push(bet); table.append(button);
    }
    const range=(start,length)=>Array.from({length},(_,i)=>start+i);
    position("0",[0],0,0,1,3,"green");
    for(let i=0;i<12;i++){
        const a=3*i+1, x=i+1;
        for(let j=0;j<3;j++){
            const n=a+j,y=2-j;
            position(String(n),[n],x,y,1,1,colour(n));
            if(j<2) position("•",[n,n+1],x+.22,y-.20,.56,.40,"target","Split");
            if(i<11) position("•",[n,n+3],x+.78,y+.22,.44,.56,"target","Split");
            if(!i) position("•",[0,n],.78,y+.22,.44,.56,"target","Split");
            if(i<11 && j<2) position("◆",[n,n+1,n+3,n+4],x+.75,y-.25,.5,.5,"target","Corner");
        }
        position(String(a)+"–"+(a+2),range(a,3),x+.04,2.77,.92,.46,"target","Street");
        if(i<11) position(String(a)+"–"+(a+5),range(a,6),x+.54,2.77,.92,.46,"target","Six line");
    }
    [[0,2,3],[0,1,2],[0,1,2,3]].forEach((nums,i)=>position(nums.join("/"),nums,.4,i+.7,1.2,.56,"target","Zero combinations"));
    for(let j=0;j<3;j++){
        position("2:1",range(1,12).map(i=>3*i-j),13,j,1,1,"outside");
        position(["1st 12","2nd 12","3rd 12"][j],range(j*12+1,12),1+j*4,3,4,1,"outside");
    }
    const all=range(1,36);
    const outside=[["1–18",all.slice(0,18)],["Even",all.filter(n=>n%2===0)],["Red",all.filter(n=>reds.has(n))],["Black",all.filter(n=>!reds.has(n))],["Odd",all.filter(n=>n%2)],["19–36",all.slice(18)]];
    outside.forEach(([label,nums],i)=>position(label,nums,1+i*2,4,2,1,label.toLowerCase()+" outside"));
    function refresh(){
        const mode=get("mode").value;
        const totals=new Map();
        for(const {bet,amount} of placements) totals.set(bet,(totals.get(bet)||0)+amount);
        for(const bet of positions){
            bet.button.hidden=!!bet.mode && bet.mode!==mode;
            bet.button.disabled=busy || (!bet.mode && bet.numbers.length===1 && mode!=="Straight up");
            const amount=totals.get(bet);
            if(amount) bet.button.dataset.bet=amount; else delete bet.button.dataset.bet;
        }
        get("hint").textContent=modes[mode]; get("total").textContent=total();
        get("slip").textContent=Array.from(totals,([bet,amount])=>bet.name+" × "+amount).join("  ·  ") || "No bets placed.";
        get("undo").disabled=get("clear").disabled=busy || !placements.length;
        get("play").disabled=busy || !placements.length || total()>balance;
        for(const button of get("chips").children) button.setAttribute("aria-pressed",Number(button.value)===chip);
    }
    for(const value of [1,5,10,25,100]){
        const b=document.createElement("button"); b.value=value; b.textContent=value;
        b.onclick=()=>{chip=value;refresh()}; get("chips").append(b);
    }
    get("mode").onchange=refresh;
    get("undo").onclick=()=>{placements.pop();refresh()};
    get("clear").onclick=()=>{placements=[];refresh()};
    function draw(){
        const number=Math.floor(Math.random()*37);
        const wins=placements.filter(p=>p.bet.numbers.includes(number));
        const payout=wins.reduce((sum,p)=>sum+p.amount*(36/p.bet.numbers.length),0);
        return {number,payout,label:number+" "+colour(number),winners:[...new Set(wins.map(p=>p.bet.name))].join(", ")};
    }
    function spin(result){
        refresh();
        const target=(360-wheel.indexOf(result.number)*360/37)%360;
        angle+=720+(target-angle%360+360)%360;
        get("wheel").style.transform="rotate("+angle+"deg)";
        get("last").textContent="Wheel spinning…";
    }
    function finish(result){
        get("last").textContent=result.label;
        placements=[];
        if(result.winners) get("outcome").textContent+=" Winning bets: "+result.winners+".";
    }
    return {total,draw,spin,finish,setBalance(value){balance=value;refresh()}};
})();