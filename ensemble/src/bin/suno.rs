// Variable-size music-only rig. All starts after the leader's space are guest IPC.
use icon_core::{
    icon2::{rom_with_nvram, workstation_nvram, Board, Icon2, Variant},
    machine::CPU_HZ,
    session::Rig,
};
use std::{
    env, fs,
    io::{BufWriter, Write},
};
#[path = "../prompts.rs"]
mod prompts;
fn ws(r: &mut Rig, k: usize) -> &mut Board {
    &mut r.lan.icon2[k].as_mut().unwrap().board
}
fn port(r: &mut Rig, k: usize, p: u16) -> u8 {
    ws(r, k).ports.get(&p).copied().unwrap_or(0)
}
fn idle(r: &mut Rig, t: f64) {
    r.lan.run((CPU_HZ as f64 * t) as u64);
}
fn main() {
    let args: Vec<_> = env::args().collect();
    let ticks: usize = args[3].parse().unwrap();
    let nodes: Vec<u8> = args[4..].iter().map(|s| s.parse().unwrap()).collect();
    let n = nodes.len();
    assert!((1..=10).contains(&n) && nodes[0] == 24);
    let mut r = Rig::new(&fs::read(&args[1]).unwrap(), 0).unwrap();
    r.ram_kb = 1024;
    r.power_on_fileserver(Some(fs::read(&args[2]).unwrap()), None)
        .unwrap();
    r.wait_login(0).unwrap();
    let user = env::var("QNX_USER").unwrap();
    let pass = env::var("QNX_PASS").unwrap();
    r.login(0, &user, &pass).unwrap();
    for (k, &node) in nodes.iter().enumerate() {
        r.lan.power_on_icon2(
            k,
            Icon2::new(rom_with_nvram(workstation_nvram(node, 1, Variant::Video))),
        );
        idle(&mut r, 18.);
    }
    println!("LEXICON + {n} ICON2s");
    for (cmd, t, prompt) in [
        (user.as_str(), 8., prompts::LOGIN),
        (pass.as_str(), 14., prompts::PASSWORD),
        ("stty -edit -echo", 3., prompts::SHELL),
    ] {
        prompts::send(&mut r, n, prompt, cmd);
        idle(&mut r, t);
    }
    for k in 0..n {
        ws(&mut r, k).type_text(&format!("/suno/play /suno/r{k} {k}\r"));
        idle(&mut r, 1.);
    }
    for _ in 0..90 {
        if (0..n).all(|k| port(&mut r, k, 0xf700) & 7 == 5) {
            break;
        }
        idle(&mut r, 2.);
    }
    idle(&mut r, 3.);
    let mut audio: Vec<_> = (0..n)
        .map(|k| BufWriter::new(fs::File::create(format!("{k}.f32")).unwrap()))
        .collect();
    for k in 0..n {
        assert_eq!(port(&mut r, k, 0xf700) & 7, 5, "player {k} did not load");
        assert_eq!(port(&mut r, k, 0xf7e0) & 1, 0);
        ws(&mut r, k).audio_restart();
    }
    let mut first = vec![0; n];
    let start = r.seconds();
    ws(&mut r, 0).type_text(" ");
    for frame in 0..ticks + 80 {
        let end = start + (frame + 1) as f64 / 20.;
        while r.seconds() < end {
            let remaining = ((end - r.seconds()) * CPU_HZ as f64).ceil() as u64;
            r.lan
                .run(remaining.clamp(1, if frame < 60 { 100 } else { CPU_HZ as u64 / 500 }));
            for (k, onset) in first.iter_mut().enumerate() {
                let control = port(&mut r, k, 0xf7e0);
                if control & 9 == 9 {
                    assert_eq!(control & 16, 0);
                    if *onset == 0 {
                        *onset = ((r.seconds() - start) * 1e6).round() as u64;
                    }
                }
            }
        }
        for (k, file) in audio.iter_mut().enumerate() {
            for s in ws(&mut r, k).take_audio(22050) {
                file.write_all(&s.to_le_bytes()).unwrap();
            }
            if frame == ticks / 2 + 18 && port(&mut r, k, 0xf700) & 7 == 5 {
                fs::write(format!("{k}.rgba"), ws(&mut r, k).render_rgba()).unwrap();
            }
        }
        if frame == 60 {
            println!("DAC starts (us) {first:?}");
            assert!(first.iter().all(|&t| t > 0));
        }
    }
    for file in &mut audio {
        file.flush().unwrap();
    }
    idle(&mut r, 6.);
    fs::write("results.img", r.hard_disk().unwrap()).unwrap();
    fs::write("starts.json", format!("{first:?}")).unwrap();
    for k in 0..n {
        assert_ne!(port(&mut r, k, 0xf700) & 7, 5);
    }
}
