from flask import Flask, request, jsonify, render_template_string
import time, heapq, random

app = Flask(__name__)

# -------------------- HTML --------------------

html = """
<!DOCTYPE html>
<html>
<head>
<title>AI Game Solver</title>
<style>
body {
    background: linear-gradient(135deg,#0f172a,#1e293b);
    color:white;
    font-family:Arial;
    text-align:center;
}
.grid {
    display:grid;
    grid-template-columns:repeat(3,80px);
    gap:5px;
    justify-content:center;
    margin-top:20px;
}
.cell {
    width:80px;height:80px;
    background:rgba(255,255,255,0.1);
    display:flex;
    justify-content:center;
    align-items:center;
    font-size:24px;
    border-radius:10px;
}
button,input,select {
    padding:10px;margin:5px;border:none;border-radius:5px;
}
#msg { color: #f87171; font-weight: bold; }
</style>
</head>

<body>

<h1>🧠 AI Game Solver</h1>

<h2>🧩 8 Puzzle</h2>
<input id="input" placeholder="1 2 3 4 0 6 7 5 8">
<button onclick="solve()">Solve</button>
<button onclick="randomPuzzle()">Random</button>

<div id="msg"></div>
<div id="stats"></div>
<div id="grid" class="grid"></div>
<input type="range" id="slider" min="0" value="0">

<hr>

<h2>🎮 Tic Tac Toe</h2>
<select id="level">
<option value="easy">Easy</option>
<option value="hard">Hard</option>
</select>

<div id="board" class="grid"></div>
<h3 id="result"></h3>
<button onclick="reset()">Reset</button>

<script>
let steps = [];
let board = Array(9).fill("");

function renderPuzzle(state){
    let grid=document.getElementById("grid");
    grid.innerHTML="";
    state.forEach(n=>{
        let d=document.createElement("div");
        d.className="cell";
        d.innerText=n===0?"":n;
        grid.appendChild(d);
    });
}

function solve(){
    document.getElementById("msg").innerText="";
    let val=document.getElementById("input").value;

    fetch('/puzzle',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({state:val})
    })
    .then(r=>r.json())
    .then(data=>{
        if(data.error){
            document.getElementById("msg").innerText=data.error;
            return;
        }

        steps=data.solution;
        document.getElementById("slider").max=steps.length-1;

        document.getElementById("stats").innerHTML=
            "Moves: "+data.steps+" | Time: "+data.time+"s";

        renderPuzzle(steps[0]);
    });
}

document.getElementById("slider").oninput=function(){
    renderPuzzle(steps[this.value]);
}

function isSolvable(arr){
    let inv=0;
    let a=arr.filter(x=>x!==0);
    for(let i=0;i<a.length;i++){
        for(let j=i+1;j<a.length;j++){
            if(a[i]>a[j]) inv++;
        }
    }
    return inv%2===0;
}

function randomPuzzle(){
    let arr;
    do{
        arr=[1,2,3,4,5,6,7,8,0];
        arr.sort(()=>Math.random()-0.5);
    }while(!isSolvable(arr));

    document.getElementById("input").value=arr.join(" ");
}

function renderBoard(){
    let html="";
    for(let i=0;i<9;i++){
        html+=`<div class="cell" onclick="move(${i})">${board[i]}</div>`;
    }
    document.getElementById("board").innerHTML=html;
}

function checkWin(){
    let w=[[0,1,2],[3,4,5],[6,7,8],
           [0,3,6],[1,4,7],[2,5,8],
           [0,4,8],[2,4,6]];
    for(let c of w){
        if(board[c[0]] && board[c[0]]===board[c[1]] && board[c[1]]===board[c[2]])
            return board[c[0]];
    }
    return null;
}

function move(i){
    if(board[i]!="") return;
    board[i]="X";

    if(checkWin()){ document.getElementById("result").innerText="You Win!"; return; }

    fetch('/ai',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({
            board:board,
            level:document.getElementById("level").value
        })
    })
    .then(r=>r.json())
    .then(data=>{
        if(data.move!=-1) board[data.move]="O";
        if(checkWin()) document.getElementById("result").innerText="AI Wins!";
        renderBoard();
    });
}

function reset(){
    board=Array(9).fill("");
    document.getElementById("result").innerText="";
    renderBoard();
}

renderBoard();
</script>

</body>
</html>
"""

# -------------------- SOLVABILITY CHECK --------------------

def is_solvable(state):
    arr = [x for x in state if x != 0]
    inv = 0
    for i in range(len(arr)):
        for j in range(i+1, len(arr)):
            if arr[i] > arr[j]:
                inv += 1
    return inv % 2 == 0

# -------------------- A* PUZZLE --------------------

goal = (1,2,3,4,5,6,7,8,0)

def h(state):
    return sum(abs(i//3 - state.index(i)//3) + abs(i%3 - state.index(i)%3)
               for i in range(1,9))

def solve_puzzle(start):
    pq=[(h(start),0,start,[])]
    visited=set()

    while pq:
        _,cost,state,path=heapq.heappop(pq)

        if state in visited:
            continue
        visited.add(state)

        path=path+[list(state)]

        if state==goal:
            return path

        zero=state.index(0)
        for dx,dy in [(-1,0),(1,0),(0,-1),(0,1)]:
            x,y=zero//3+dx,zero%3+dy
            if 0<=x<3 and 0<=y<3:
                new=list(state)
                swap=x*3+y
                new[zero],new[swap]=new[swap],new[zero]
                heapq.heappush(pq,(cost+1+h(tuple(new)),cost+1,tuple(new),path))

    return []

# -------------------- TIC TAC TOE --------------------

def check(b):
    wins=[[0,1,2],[3,4,5],[6,7,8],
          [0,3,6],[1,4,7],[2,5,8],
          [0,4,8],[2,4,6]]
    for w in wins:
        if b[w[0]] and b[w[0]]==b[w[1]]==b[w[2]]:
            return b[w[0]]
    return None

def minimax(board,is_max):
    win=check(board)
    if win=="O": return 1
    if win=="X": return -1
    if "" not in board: return 0

    if is_max:
        best=-100
        for i in range(9):
            if board[i]=="":
                board[i]="O"
                best=max(best,minimax(board,False))
                board[i]=""
        return best
    else:
        best=100
        for i in range(9):
            if board[i]=="":
                board[i]="X"
                best=min(best,minimax(board,True))
                board[i]=""
        return best

def best_move(board):
    best=-100
    move=-1
    for i in range(9):
        if board[i]=="":
            board[i]="O"
            score=minimax(board,False)
            board[i]=""
            if score>best:
                best=score
                move=i
    return move

# -------------------- ROUTES --------------------

@app.route('/')
def home():
    return render_template_string(html)

@app.route('/puzzle', methods=['POST'])
def puzzle():
    start = tuple(map(int, request.json['state'].split()))

    if not is_solvable(start):
        return jsonify({'error': '❌ Unsolvable Puzzle!'})

    t1=time.time()
    sol=solve_puzzle(start)
    t2=time.time()

    return jsonify({
        'solution': sol,
        'steps': len(sol)-1,
        'time': round(t2-t1,4)
    })

@app.route('/ai', methods=['POST'])
def ai():
    board=request.json['board']
    level=request.json['level']

    if level=="easy":
        empty=[i for i in range(9) if board[i]==""]
        move=random.choice(empty) if empty else -1
    else:
        move=best_move(board)

    return jsonify({'move':move})

# -------------------- RUN --------------------

if __name__ == '__main__':
    app.run(debug=True)