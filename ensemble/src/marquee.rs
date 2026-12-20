use super::*;
pub fn record(r: &mut Rig) {
    let slots = [
        8, 16, 9, 17, 13, 21, 14, 22, 15, 23, 10, 11, 12, 18, 19, 20, 25, 26, 27, 28, 29, 0, 1, 5,
        6, 7, 2, 4, 24, 30, 31,
    ];
    r.type_text(0, "/pipe/marq 3\r").unwrap();
    idle(r, 3.);
    for (k, slot) in slots.iter().enumerate() {
        ws(r, k).type_text(&format!("/pipe/marq {slot}\r"));
        idle(r, 1.2);
    }
    for _ in 0..20 {
        if (0..31).all(|k| mode(r, k) == 5) {
            break;
        }
        idle(r, 2.);
    }
    println!(
        "ready {} {:?}",
        r.seconds(),
        (0..31).map(|k| mode(r, k)).collect::<Vec<_>>()
    );
    assert!((0..31).all(|k| mode(r, k) == 5));
    idle(r, 2.);
    let mut out = BufWriter::new(fs::File::create("build/title.rgb").unwrap());
    let mut events = fs::File::create("build/clock").unwrap();
    r.type_text(0, "\r").unwrap();
    broadcast(r, "\r", 31);
    let start = r.seconds();
    for i in 0..260 {
        idle(r, 0.05);
        let mode0 = mode(r, 0);
        writeln!(
            events,
            "{} {:.6} {} {}",
            i,
            r.seconds() - start,
            r.lan.packets,
            mode0
        )
        .unwrap();
        for k in 0..32 {
            let im = if k == 31 {
                r.machine(0).unwrap().board.render_rgba()
            } else {
                ws(r, k).render_rgba()
            };
            assert_eq!(im.len(), 640 * 240 * 4);
            for row in im.chunks_exact(640 * 4).skip(2).step_by(4) {
                for p in row.chunks_exact(32) {
                    out.write_all(&p[16..19]).unwrap();
                }
            }
        }
    }
    idle(r, 2.);
    assert!((0..31).all(|k| mode(r, k) == 0));
    println!("restored {}", r.seconds());
}
