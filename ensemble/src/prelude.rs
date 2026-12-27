// Second, independent mixed boot. Only capture login prompts before typing,
// and just the last public shell row after authentication.
use super::*;
fn image(r: &mut Rig, k: usize) -> Vec<u8> {
    if k < 27 {
        ws(r, k).render_rgba()
    } else {
        r.machine(k - 27).unwrap().board.render_rgba()
    }
}
pub fn still(r: &mut Rig, k: usize, phase: &str) {
    let rgba = image(r, k);
    let public = match phase {
        "launch" | "concert" => &rgba[230 * 640 * 4..],
        _ => &rgba[..],
    };
    fs::write(format!("{phase}-{}.rgba", SLOTS[k]), public).unwrap();
}
fn type_at(r: &mut Rig, k: usize, s: &str) {
    if k < 27 {
        ws(r, k).type_text(s)
    } else {
        r.type_text(k - 27, s).unwrap()
    }
}
fn graphics(r: &mut Rig, k: usize) -> bool {
    if k < 27 {
        ready(r, k)
    } else {
        r.machine_mut(k - 27).unwrap().board.io_read8(0xf983) & 4 == 0
    }
}
pub fn record(r: &mut Rig) {
    for (k, slot) in SLOTS.iter().enumerate() {
        type_at(r, k, &format!("/pipe/marq {slot}"));
    }
    idle(r, 3.);
    for k in 0..32 {
        still(r, k, "launch");
    }
    for k in 0..32 {
        type_at(r, k, "\r");
        idle(r, 1.2);
    }
    for _ in 0..30 {
        if (0..32).all(|k| graphics(r, k)) {
            break;
        }
        idle(r, 1.);
    }
    for k in 0..32 {
        assert!(graphics(r, k), "failed to arm cell {}", SLOTS[k]);
    }
    idle(r, 2.);
    println!("32 ready {}", r.seconds());
    let mut out = BufWriter::new(fs::File::create("title.rgb").unwrap());
    let mut clock = fs::File::create("title.clock").unwrap();
    for k in 0..32 {
        type_at(r, k, "\r");
    }
    let start = r.seconds();
    for i in 0..260 {
        idle(r, 0.05);
        writeln!(clock, "{} {:.6} {}", i, r.seconds() - start, r.lan.packets).unwrap();
        for k in 0..32 {
            let im = image(r, k);
            for row in im.chunks_exact(640 * 4).skip(2).step_by(4) {
                for p in row.chunks_exact(32) {
                    out.write_all(&p[16..19]).unwrap();
                }
            }
        }
    }
    out.flush().unwrap();
    idle(r, 2.);
    prompts::wait(r, 27, prompts::SHELL);
    for k in 0..32 {
        assert!(!graphics(r, k));
        let cmd = if k < 27 {
            command(k)
        } else if k == 27 {
            "/pipe/top".to_string()
        } else {
            format!("/pipe/sing /pipe/r{k} {}", k - 28)
        };
        type_at(r, k, &cmd);
    }
    idle(r, 4.);
    for k in 0..32 {
        still(r, k, "concert");
    }
    println!("32 restored {}", r.seconds());
}
