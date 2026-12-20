// Local recorder. One LEXICON, 16 performers and up to 15 more ICON2 stations.
use icon_core::{
    icon2::{rom_with_nvram, workstation_nvram, Board, Icon2, Variant},
    machine::CPU_HZ,
    session::Rig,
};
use std::{
    env, fs,
    io::{BufWriter, Write},
};
const N: usize = 16;
const IDS: [usize; 31] = [
    24, 16, 17, 18, 19, 20, 21, 22, 23, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39,
    40, 41, 42, 43, 44, 45, 46,
];
fn ws(r: &mut Rig, k: usize) -> &mut Board {
    &mut r.lan.icon2[k].as_mut().unwrap().board
}
fn port(r: &mut Rig, k: usize, p: u16) -> u8 {
    ws(r, k).ports.get(&p).copied().unwrap_or(0)
}
fn mode(r: &mut Rig, k: usize) -> u8 {
    port(r, k, 0xf700) & 7
}
fn idle(r: &mut Rig, t: f64) {
    r.lan.run((CPU_HZ as f64 * t) as u64);
}
fn broadcast(r: &mut Rig, s: &str, stations: usize) {
    for k in 0..stations {
        ws(r, k).type_text(s);
    }
}
fn show(r: &mut Rig) {
    for k in 0..N {
        if mode(r, k) != 5 {
            println!(
                "{} {:?}",
                IDS[k],
                ws(r, k)
                    .screen_text()
                    .trim()
                    .lines()
                    .rev()
                    .take(4)
                    .collect::<Vec<_>>()
            );
        }
    }
}
fn snapshot(r: &mut Rig, phase: &str, n: usize) {
    if env::var_os("PIPE_GRID").is_none() {
        return;
    }
    let dir = format!("build/capture/{phase}");
    fs::create_dir_all(&dir).unwrap();
    let user = env::var("QNX_USER").unwrap();
    let pass = env::var("QNX_PASS").unwrap();
    let save = |id: usize, text: String| {
        let mut clean = text;
        for key in [&pass, &user] {
            if !key.is_empty() {
                clean = clean.replace(key, "****");
            }
        }
        fs::write(format!("{dir}/{id}.txt"), clean).unwrap();
    };
    save(1, r.screen(0).unwrap());
    if phase == "server" || phase == "command" || phase == "login" {
        fs::write(
            format!("{dir}/1.rgba"),
            r.machine(0).unwrap().board.render_rgba(),
        )
        .unwrap();
    }
    if !phase.starts_with("boot") && phase != "server" {
        for k in 0..n {
            if phase == "login" || phase == "command" {
                fs::write(format!("{dir}/{}.rgba", IDS[k]), ws(r, k).render_rgba()).unwrap();
            }
            save(IDS[k], ws(r, k).screen_text());
        }
    } else if n > 0 {
        fs::write(
            format!("{dir}/{}.rgba", IDS[n - 1]),
            ws(r, n - 1).render_rgba(),
        )
        .unwrap();
        save(IDS[n - 1], ws(r, n - 1).screen_text());
    }
    fs::write(
        format!("{dir}/stats"),
        format!("{} {} {:?}", r.seconds(), r.lan.packets, r.lan.activity),
    )
    .unwrap();
}
#[path = "../marquee.rs"]
mod marquee;
#[path = "../prompts.rs"]
mod prompts;
fn main() {
    let args: Vec<_> = env::args().collect();
    let mut r = Rig::new(&fs::read(&args[1]).unwrap(), 0).unwrap();
    r.ram_kb = 1024;
    let out = "build/capture";
    fs::create_dir_all(out).unwrap();
    r.power_on_fileserver(Some(fs::read(&args[2]).unwrap()), None)
        .unwrap();
    let lab = env::var_os("PIPE_LAB").is_some();
    let train = lab || env::var_os("PIPE_TRAIN").is_some();
    let stations = if lab {
        31
    } else if train {
        21
    } else {
        N
    };
    let grid = env::var_os("PIPE_GRID").is_some();
    assert!(
        !train || (grid && env::var_os("PIPE_METERS").is_some()),
        "PIPE_TRAIN needs PIPE_GRID and PIPE_METERS for the complete capture"
    );
    if grid {
        for i in 0..6 {
            idle(&mut r, 5.);
            snapshot(&mut r, &format!("server{i}"), 0);
        }
    }
    r.wait_login(0).unwrap();
    snapshot(&mut r, "server", 0);
    let user = env::var("QNX_USER").unwrap();
    let pass = env::var("QNX_PASS").unwrap();
    r.login(0, &user, &pass).unwrap();
    snapshot(&mut r, "online", 0);
    println!("LEXICON ready");
    for k in 0..stations {
        r.lan.power_on_icon2(
            k,
            Icon2::new(rom_with_nvram(workstation_nvram(
                IDS[k] as u8,
                1,
                Variant::Video,
            ))),
        );
        if grid {
            for j in 0..3 {
                idle(&mut r, 6.);
                snapshot(&mut r, &format!("boot{k}-{j}"), k + 1);
            }
        } else {
            idle(&mut r, 18.);
        }
    }
    prompts::wait(&mut r, stations, prompts::LOGIN);
    for k in 0..stations {
        fs::write(format!("build/boot{k}.rgba"), ws(&mut r, k).render_rgba()).unwrap();
    }
    println!("booted {}", r.seconds());
    snapshot(&mut r, "login", stations);
    if !grid {
        show(&mut r);
    }
    if grid {
        r.type_text(0, "ls /pipe\r").unwrap();
        if train {
            idle(&mut r, 2.);
            r.type_text(0, "ls /pipe\r").unwrap();
            idle(&mut r, 2.);
        }
    }
    for ((cmd, t), prompt) in [
        (&user, 8.),
        (&pass, 14.),
        (
            &String::from(if grid {
                "stty -edit"
            } else {
                "stty -edit -echo"
            }),
            3.,
        ),
    ]
    .into_iter()
    .zip([prompts::LOGIN, prompts::PASSWORD, prompts::SHELL])
    {
        prompts::send(&mut r, stations, prompt, cmd);
        idle(&mut r, if train { t + 6. } else { t });
        if t == 8. {
            prompts::wait(&mut r, stations, prompts::PASSWORD);
        } else {
            prompts::wait(&mut r, stations, prompts::SHELL);
        }
        if grid {
            let phase = if t == 8. {
                "password"
            } else if t == 14. {
                "shell"
            } else {
                "stty"
            };
            snapshot(&mut r, phase, stations);
        }
    }
    if lab && env::var_os("PIPE_TITLE").is_some() {
        marquee::record(&mut r);
        return;
    }
    if lab {
        r.type_text(0, "/pipe/top").unwrap();
        idle(&mut r, 1.);
    }
    if grid {
        for k in 0..stations {
            let (name, index) = if k >= 16 {
                ("unit", k - 16)
            } else if k < 10 {
                ("pipe", k)
            } else {
                ("video", k - 10)
            };
            let arg = if lab && k >= 16 {
                format!("{}{}", index % 5, index / 5)
            } else {
                index.to_string()
            };
            ws(&mut r, k).type_text(&format!("/pipe/{name} /pipe/r{} {arg}", IDS[k]));
        }
        idle(&mut r, 3.);
        snapshot(&mut r, "command", stations);
        if env::var_os("PIPE_PROLOGUE").is_some() {
            return;
        }
    }
    // Receivers must register their private QNX names before publishers load.
    if lab {
        r.type_text(0, "\r").unwrap();
        idle(&mut r, 3.);
        fs::write(
            format!("{out}/top.rgba"),
            r.machine(0).unwrap().board.render_rgba(),
        )
        .unwrap();
    }
    let mut receivers: Vec<_> = (16..stations).collect();
    if lab {
        receivers.reverse();
    }
    for k in receivers.into_iter().chain(0..16) {
        let (name, index) = if k >= 16 {
            ("unit", k - 16)
        } else if k < 10 {
            ("pipe", k)
        } else {
            ("video", k - 10)
        };
        if grid {
            ws(&mut r, k).type_text("\r");
        } else {
            ws(&mut r, k).type_text(&format!("/pipe/{name} /pipe/r{} {index}\r", IDS[k]));
        }
        if k == 0 || k >= 16 {
            // Finish the leader's ARCNET file reads before peer discovery starts.
            for _ in 0..30 {
                idle(&mut r, 1.);
                if mode(&mut r, k) == 5 {
                    break;
                }
            }
            println!("launch {} mode {}", IDS[k], mode(&mut r, k));
            if mode(&mut r, k) != 5 {
                fs::write(format!("{out}/failed.rgba"), ws(&mut r, k).render_rgba()).unwrap();
                fs::write(format!("{out}/results.img"), r.hard_disk().unwrap()).unwrap();
                panic!("failed to start {}", IDS[k]);
            }
        } else {
            idle(&mut r, 1.);
        }
    }
    for i in 0..64 {
        idle(&mut r, 5.);
        let modes: Vec<_> = (0..stations).map(|k| mode(&mut r, k)).collect();
        println!("arm {} {modes:?}", r.seconds());
        if grid {
            snapshot(&mut r, &format!("arm{i}"), stations);
        }
        if modes.iter().all(|&m| m == 5) {
            break;
        }
        if i % 8 == 7 {
            fs::write("build/state.img", r.hard_disk().unwrap()).unwrap();
        }
    }
    assert!((0..stations).all(|k| mode(&mut r, k) == 5));
    idle(&mut r, 3.);
    let mut audio: Vec<_> = IDS[..10]
        .iter()
        .map(|id| BufWriter::new(fs::File::create(format!("{out}/{id}.f32")).unwrap()))
        .collect();
    let mut meters: Vec<_> = IDS[..10]
        .iter()
        .filter(|_| env::var_os("PIPE_METERS").is_some())
        .map(|id| BufWriter::new(fs::File::create(format!("{out}/{id}.meter")).unwrap()))
        .collect();
    let mut tiles: Vec<_> = IDS[10..16]
        .iter()
        .map(|id| BufWriter::new(fs::File::create(format!("{out}/{id}.tile")).unwrap()))
        .collect();
    let header =
        |r: &mut Rig, k: usize| u16::from_le_bytes([port(r, k, 0xf708), port(r, k, 0xf709)]);
    let mut pages: Vec<_> = (10..N).map(|k| header(&mut r, k)).collect();
    let mut units: Vec<_> = (16..stations)
        .map(|k| BufWriter::new(fs::File::create(format!("{out}/{}.unit", IDS[k])).unwrap()))
        .collect();
    let mut fronts: Vec<_> = (16..stations).map(|k| header(&mut r, k)).collect();
    let mut updates = vec![0usize; stations - 16];
    let mut lex = lab.then(|| BufWriter::new(fs::File::create(format!("{out}/1.rgb")).unwrap()));
    let mut flips = [0; 6];
    let mut first = [0; N];
    let mut last = [0; N];
    // Open the rendezvous first, then admit one peer at a time.
    ws(&mut r, 0).type_text(" ");
    for k in 1..N {
        idle(&mut r, 0.25);
        ws(&mut r, k).type_text(" ");
    }
    for k in 0..N {
        ws(&mut r, k).audio_restart();
    }
    let start = r.seconds();
    let mut network =
        grid.then(|| BufWriter::new(fs::File::create(format!("{out}/network")).unwrap()));
    for frame in 0..169 * 15 {
        let end = start + (frame + 1) as f64 / 15.;
        while r.seconds() < end {
            let remain = ((end - r.seconds()) * CPU_HZ as f64).ceil() as u64;
            r.lan.run(remain.clamp(
                1,
                if frame < 45 || frame > 2460 {
                    100
                } else {
                    3500
                },
            ));
            let us = ((r.seconds() - start) * 1e6).round() as u64;
            for k in 16..stations {
                let h = header(&mut r, k);
                let j = k - 16;
                if h != fronts[j]
                    && mode(&mut r, k) == 5
                    && updates[j] < if k >= 21 { 413 } else { 826 }
                {
                    let at = 16 * h as usize;
                    units[j].write_all(&us.to_le_bytes()).unwrap();
                    units[j]
                        .write_all(&ws(&mut r, k).ram[at..at + if lab { 38432 } else { 3 * 38432 }])
                        .unwrap();
                    fronts[j] = h;
                    updates[j] += 1;
                }
            }
            for k in 0..N {
                if port(&mut r, k, 0xf7e0) & 9 != 9 {
                    continue;
                }
                if first[k] == 0 {
                    first[k] = us;
                }
                last[k] = us;
                if k >= 10 {
                    let h = header(&mut r, k);
                    if pages[k - 10] != h {
                        assert_eq!(port(&mut r, k, 0xf700) & 39, 37);
                        pages[k - 10] = h;
                        flips[k - 10] += 1;
                        let at = h as usize * 16;
                        let file = &mut tiles[k - 10];
                        file.write_all(&us.to_le_bytes()).unwrap();
                        file.write_all(&ws(&mut r, k).ram[at..at + 38432]).unwrap();
                    }
                }
            }
        }
        if let Some(file) = network.as_mut() {
            writeln!(file, "{} {} {:?}", frame, r.lan.packets, r.lan.activity).unwrap();
        }
        if frame % 3 == 0 {
            if let Some(file) = lex.as_mut() {
                let rgb: Vec<u8> = r
                    .machine(0)
                    .unwrap()
                    .board
                    .render_rgba()
                    .chunks_exact(8)
                    .flat_map(|p| p[..3].iter().copied())
                    .collect();
                file.write_all(&rgb).unwrap();
            }
            for (k, file) in meters.iter_mut().enumerate() {
                if mode(&mut r, k) != 5 {
                    continue;
                }
                let at = header(&mut r, k) as usize * 16;
                let us = ((r.seconds() - start) * 1e6).round() as u64;
                file.write_all(&us.to_le_bytes()).unwrap();
                file.write_all(&ws(&mut r, k).ram[at..at + 38432]).unwrap();
            }
        }
        for k in 0..10 {
            for sample in ws(&mut r, k).take_audio(22050) {
                audio[k].write_all(&sample.to_le_bytes()).unwrap();
            }
        }
        if frame % 225 == 0 {
            println!("{} s {first:?} {flips:?} units {updates:?}", frame / 15);
        }
        if frame == 120 && first.contains(&0) {
            break;
        }
    }
    idle(&mut r, 8.);
    snapshot(&mut r, "done", stations);
    println!("units {updates:?}");
    println!("DAC {first:?} {last:?} flips {flips:?}");
    fs::write(format!("{out}/results.img"), r.hard_disk().unwrap()).unwrap();
    fs::write(
        format!("{out}/clock.txt"),
        format!("DAC us start {first:?} last {last:?}\n"),
    )
    .unwrap();
    assert!(!first.contains(&0));
}
