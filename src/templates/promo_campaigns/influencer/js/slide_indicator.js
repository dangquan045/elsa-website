function commonIndicator(pos, max_pos, id_prefix) {
    try {
        if (pos > max_pos) {
            pos = 0;
        } else if (pos < 0) {
            pos = max_pos;
        }
        

        for (let p = 0; p <= max_pos; p++) {
            document.getElementById(id_prefix + p).classList.remove("active");
        }
        
        document.getElementById(id_prefix + pos).classList.add("active");
    } catch (err) {
    }
}

function autorunInd(pointer, time, runner){
    setInterval(function () {
        pointer.ind++;
        if (pointer.ind > pointer.max) {
            pointer.ind = pointer.min;
        }
        runner(pointer.ind);
    }, time);
}