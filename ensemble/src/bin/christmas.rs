// Christmas Wall on twelve ICON2s. All starts after the leader's space are guest IPC.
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
    assert_eq!(args.len(), 4, "christmas ROM DISK startup|performance");
    let startup = match args[3].as_str() {
        "startup" => true,
        "performance" => false,
        _ => panic!("expected startup or performance"),
    };
    let ticks = 3000;
    let nodes = [24, 16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 27];
    let n = nodes.len();
    if startup {
        fs::create_dir("boot").unwrap();
    }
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
        if startup {
            for i in 0..76 {
                idle(&mut r, 0.5);
                let data = ws(&mut r, k).render_rgba();
                fs::write(format!("boot/{k}-{i}.rgb"), data).unwrap();
                if prompts::ready(&mut r, k, prompts::LOGIN) {
                    println!("LOGIN {k} {node} {i} {}", r.lan.packets);
                    break;
                }
            }
            assert!(prompts::ready(&mut r, k, prompts::LOGIN));
        } else {
            for _ in 0..38 {
                idle(&mut r, 1.);
                if prompts::ready(&mut r, k, prompts::LOGIN) {
                    break;
                }
            }
        }
    }
    println!("LEXICON + {n} ICON2s");
    for (cmd, t, prompt) in [
        (user.as_str(), 8., prompts::LOGIN),
        (pass.as_str(), 14., prompts::PASSWORD),
        (
            if startup {
                "stty -edit"
            } else {
                "stty -edit -echo"
            },
            3.,
            prompts::SHELL,
        ),
    ] {
        prompts::send(&mut r, n, prompt, cmd);
        idle(&mut r, t);
    }
    if startup {
        prompts::wait(&mut r, n, prompts::SHELL);
        for k in 0..n {
            let buf = ws(&mut r, k).render_rgba();
            fs::write(format!("boot/shell{k}"), &buf[230 * 640 * 4..]).unwrap();
            ws(&mut r, k).type_text(&format!("/suno/play /suno/r{k} {k}"));
        }
        for i in 0..12 {
            idle(&mut r, 0.25);
            for k in 0..n {
                let buf = ws(&mut r, k).render_rgba();
                fs::write(format!("boot/cmd{k}-{i}"), &buf[230 * 640 * 4..]).unwrap();
            }
        }
        for k in 0..n {
            ws(&mut r, k).type_text("\r");
            idle(&mut r, 2.);
        }
        for t in 0..240 {
            let modes: Vec<_> = (0..n).map(|k| port(&mut r, k, 0xf700) & 7).collect();
            println!("LAUNCH {t} {} {:?}", r.lan.packets, modes);
            if modes.iter().all(|m| *m == 5) {
                idle(&mut r, 2.);
                for k in 0..n {
                    fs::write(format!("boot/active{k}"), ws(&mut r, k).render_rgba()).unwrap();
                }
                return;
            }
            idle(&mut r, 1.);
        }
        panic!("startup incomplete")
    }
    for k in 0..n {
        ws(&mut r, k).type_text(&format!("/suno/play /suno/r{k} {k}\r"));
        idle(&mut r, 2.);
    }
    for t in 0..230 {
        if t % 20 == 0 {
            println!(
                "load {} {:?}",
                t,
                (0..n).map(|k| port(&mut r, k, 0xf700)).collect::<Vec<_>>()
            );
        }
        if (0..n).all(|k| port(&mut r, k, 0xf700) & 7 == 5) {
            break;
        }
        idle(&mut r, 2.);
    }
    idle(&mut r, 3.);
    let mut audio: Vec<_> = (0..n)
        .map(|k| BufWriter::new(fs::File::create(format!("{k}.f32")).unwrap()))
        .collect();

    println!(
        "modes {:?}",
        (0..n).map(|k| port(&mut r, k, 0xf700)).collect::<Vec<_>>()
    );
    for k in 0..n {
        assert_eq!(port(&mut r, k, 0xf700) & 7, 5, "player {k} did not load");
        assert_eq!(port(&mut r, k, 0xf7e0) & 1, 0);
        ws(&mut r, k).audio_restart();
    }
    let mut film = BufWriter::new(fs::File::create("wall.rgb").unwrap());
    let mut raster = vec![0u8; 1280 * 720 * 3];
    println!("armed ARCNET {} {:?}", r.lan.packets, r.lan.activity);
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
        if frame % 2 == 0 {
            for k in 0..12 {
                let src = ws(&mut r, k).render_rgba();
                for y in 0..240 {
                    for x in 0..320 {
                        let i = ((k / 4 * 240 + y) * 1280 + k % 4 * 320 + x) * 3;
                        let j = (y * 640 + x * 2) * 4;
                        raster[i..i + 3].copy_from_slice(&src[j..j + 3]);
                    }
                }
            }
            film.write_all(&raster).unwrap();
        }
        if frame % 200 == 0 {
            println!("tick {frame}");
        }
        for (k, file) in audio.iter_mut().enumerate() {
            let samples = ws(&mut r, k).take_audio(22050);
            for s in samples {
                file.write_all(&s.to_le_bytes()).unwrap();
            }
        }
        if frame == 60 {
            println!("running ARCNET {} {:?}", r.lan.packets, r.lan.activity);
            println!("DAC starts (us) {first:?}");
            if first.contains(&0) {
                fs::write("failed.img", r.hard_disk().unwrap()).unwrap();
                panic!("missing DAC start");
            }
        }
    }
    for file in &mut audio {
        file.flush().unwrap();
    }
    println!("end ARCNET {} {:?}", r.lan.packets, r.lan.activity);
    film.flush().unwrap();
    idle(&mut r, 15.);
    fs::write("results.img", r.hard_disk().unwrap()).unwrap();
    fs::write("starts.json", format!("{first:?}")).unwrap();
    for k in 0..n {
        assert_ne!(port(&mut r, k, 0xf700) & 7, 5);
    }
}
