use icon_core::cpu::CpuBus;
use icon_core::{
    icon2::{rom_with_nvram, workstation_nvram, Board, Icon2, Variant},
    machine::CPU_HZ,
    session::Rig,
};
use std::{
    env, fs,
    io::{BufWriter, Write},
};
fn ws(r: &mut Rig, k: usize) -> &mut Board {
    &mut r.lan.icon2[k].as_mut().unwrap().board
}
fn idle(r: &mut Rig, t: f64) {
    r.lan.run((CPU_HZ as f64 * t) as u64);
}

#[allow(dead_code)]
#[path = "../prompts.rs"]
mod prompts;
// Only collect whole screens before login. After that restrict capture
// to the bottom command row, with no history or authentication rows.
fn still(r: &mut Rig, k: usize, phase: &str) {
    let rgba = if k == 31 {
        r.machine(0).unwrap().board.render_rgba()
    } else {
        ws(r, k).render_rgba()
    };
    let start = if matches!(phase, "shell" | "launch") {
        230 * 640 * 4
    } else {
        0
    };
    fs::write(format!("startup/{phase}-{k}.rgba"), &rgba[start..]).unwrap();
    println!("still {phase} {k} {:.3} {}", r.seconds(), r.lan.packets);
}
fn main() {
    let intro = env::var_os("QSB_STARTUP").is_some();
    if intro {
        fs::create_dir("startup").unwrap();
    }
    let args: Vec<_> = env::args().collect();
    let mut r = Rig::new(&fs::read(&args[1]).unwrap(), 0).unwrap();
    r.ram_kb = 1024;
    r.power_on_fileserver(Some(fs::read(&args[2]).unwrap()), None)
        .unwrap();
    r.wait_login(0).unwrap();

    if intro {
        still(&mut r, 31, "login");
    }
    let user = env::var("QNX_USER").unwrap();
    let pass = env::var("QNX_PASS").unwrap();
    r.login(0, &user, &pass).unwrap();
    r.run(0, "stty -edit").unwrap();
    for k in 0..31 {
        for trial in 1..=3 {
            r.lan.power_on_icon2(
                k,
                Icon2::new(rom_with_nvram(workstation_nvram(IDS[k], 1, Variant::Video))),
            );
            for _second in 0..45 {
                idle(&mut r, 1.);
                if intro && matches!(_second, 4 | 16 | 24) {
                    still(&mut r, k, &format!("boot{}", _second + 1));
                }
                if prompts::ready(&mut r, k, prompts::LOGIN) {
                    break;
                }
            }
            if prompts::ready(&mut r, k, prompts::LOGIN) {
                break;
            }
            println!("boot retry {} {trial}", IDS[k]);
        }
        assert!(prompts::ready(&mut r, k, prompts::LOGIN));

        if intro {
            still(&mut r, k, "login");
        }
        println!("ICON2 {} {}", IDS[k], r.seconds());
    }
    for (line, prompt, next) in [
        (user.as_str(), prompts::LOGIN, prompts::PASSWORD),
        (pass.as_str(), prompts::PASSWORD, prompts::SHELL),
        ("stty -edit", prompts::SHELL, prompts::SHELL),
    ] {
        prompts::wait(&mut r, 31, prompt);
        for k in 0..31 {
            ws(&mut r, k).type_text(&format!("{line}\r"));
            idle(&mut r, 0.5);
        }
        idle(&mut r, 3.);
        prompts::wait(&mut r, 31, next);
        println!("prompt {}", r.seconds());
    }

    if intro {
        for k in 0..31 {
            ws(&mut r, k).type_text(&format!("/blue/show /blue/r{k} {k}"));
        }
        r.type_text(0, "/blue/show /blue/r31 31").unwrap();
        idle(&mut r, 3.);
        for k in 0..32 {
            still(&mut r, k, "launch");
        }
        return;
    }
    for k in 0..31 {
        ws(&mut r, k).type_text(&format!("/blue/show /blue/r{k} {k}\r"));
        for _ in 0..120 {
            idle(&mut r, 0.5);
            if ready(&mut r, k) {
                break;
            }
        }
        assert!(ready(&mut r, k), "load {k}");
        println!("loaded {k} {}", r.seconds());
    }
    r.type_text(0, "/blue/show /blue/r31 31\r").unwrap();
    idle(&mut r, 10.);
    assert_eq!(r.machine_mut(0).unwrap().board.io_read8(0xf983) & 4, 0);
    let mut pipe = BufWriter::new(fs::File::create("wall.rgb").unwrap());
    let mut audio: Vec<_> = (0..9)
        .map(|i| BufWriter::new(fs::File::create(format!("{i}.f32")).unwrap()))
        .collect();
    for k in 0..9 {
        ws(&mut r, k).audio_restart();
    }
    r.type_text(0, " ").unwrap();
    let start = r.seconds();
    let mut first = [0u64; 9];
    let mut last = [0u64; 9];
    for frame in 0..1100 {
        let end = start + (frame + 1) as f64 / 5.;
        while r.seconds() < end {
            let cycles = ((end - r.seconds()) * CPU_HZ as f64).ceil() as u64;
            r.lan
                .run(cycles.clamp(1, if frame < 10 { 100 } else { 10000 }));
            for k in 0..9 {
                if ws(&mut r, k).ports.get(&0xf7e0).copied().unwrap_or(0) & 9 == 9 {
                    let us = ((r.seconds() - start) * 1e6).round() as u64;
                    if first[k] == 0 {
                        first[k] = us;
                    }
                    last[k] = us;
                }
            }
        }

        let mut rgb = vec![0; 640 * 240 * 3];
        for i in 0..32 {
            let data = if i == 31 {
                r.machine(0).unwrap().board.render_rgba()
            } else {
                ws(&mut r, i).render_rgba()
            };
            for (y, row) in data.chunks_exact(640 * 4).skip(2).step_by(4).enumerate() {
                let off = ((i / 8 * 60 + y) * 640 + i % 8 * 80) * 3;
                for (a, b) in rgb[off..off + 240]
                    .chunks_exact_mut(3)
                    .zip(row.chunks_exact(32))
                {
                    a.copy_from_slice(&b[16..19]);
                }
            }
        }
        pipe.write_all(&rgb).unwrap();
        for (i, file) in audio.iter_mut().enumerate() {
            let x = ws(&mut r, i).take_audio(22050);
            for s in x {
                file.write_all(&s.to_le_bytes()).unwrap();
            }
        }
        if frame % 50 == 0 {
            println!("{}s {} packets {first:?}", frame / 5, r.lan.packets);
        }
        // Retry at 1.8 s, leaving room for the DMA count-in and audit tail.
        if frame == 8 && first.iter().all(|&i| i == 0) {
            r.type_text(0, " \r").unwrap();
        }
        if frame == 16 {
            // 220 seconds minus 216.6 seconds of music and 100 ms of
            // waveform comparison margin. Fail before exporting a short take.
            assert!(
                first.iter().all(|&us| (1..=3_300_000).contains(&us)),
                "missing or late DAC start: {first:?}"
            );
        }
    }
    drop(pipe);

    idle(&mut r, 24.);
    println!("end {last:?}");
    fs::write("results.img", r.hard_disk().unwrap()).unwrap();
    assert!(!first.contains(&0));
}
fn ready(r: &mut Rig, k: usize) -> bool {
    ws(r, k).ports.get(&0xf700).copied().unwrap_or(0) & 7 == 5
}
const IDS: [u8; 31] = [
    24, 16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39,
    40, 41, 42, 43, 44, 45, 46,
];
