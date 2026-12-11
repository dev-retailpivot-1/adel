"use client";

import { useRef, useEffect } from "react";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

gsap.registerPlugin(ScrollTrigger);

// Revelado de texto con scrub: las palabras suben de opacidad 0.1 a 1.
export function TextReveal({ children, className = "", as: Tag = "span" }) {
  const ref = useRef(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const words = String(children).split(" ");
    el.innerHTML = words
      .map((w) => `<span style="display:inline-block;opacity:0.08">${w}</span>`)
      .join(" ");
    const spans = el.querySelectorAll("span");
    const tween = gsap.to(spans, {
      opacity: 1,
      stagger: 0.06,
      ease: "none",
      scrollTrigger: {
        trigger: el,
        start: "top 85%",
        end: "bottom 55%",
        scrub: 1,
      },
    });
    return () => {
      tween.scrollTrigger?.kill();
      tween.kill();
    };
  }, [children]);

  return <Tag ref={ref} className={className} />;
}

// Imagen que crece de 0.8 a 1.0 y se atenúa al salir.
export function ImageReveal({ src, alt, className = "" }) {
  const ref = useRef(null);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    gsap.set(el, { scale: 0.85, opacity: 0.6 });
    const tween = gsap.to(el, {
      scale: 1,
      opacity: 1,
      ease: "power2.out",
      scrollTrigger: {
        trigger: el,
        start: "top 90%",
        end: "top 40%",
        scrub: 1,
      },
    });
    return () => {
      tween.scrollTrigger?.kill();
      tween.kill();
    };
  }, []);

  // eslint-disable-next-line @next/next/no-img-element
  return <img ref={ref} src={src} alt={alt} className={className} />;
}

// Marquee infinito suave.
export function Marquee({ children, className = "" }) {
  const ref = useRef(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const tween = gsap.to(el, {
      xPercent: -50,
      ease: "none",
      duration: 24,
      repeat: -1,
    });
    return () => tween.kill();
  }, []);
  return (
    <div className={`overflow-hidden ${className}`}>
      <div ref={ref} className="flex gap-8 whitespace-nowrap will-change-transform">
        {children}
        {children}
      </div>
    </div>
  );
}
