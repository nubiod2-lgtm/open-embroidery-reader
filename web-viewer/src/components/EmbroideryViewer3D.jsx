import React, { useMemo, useRef, useEffect } from 'react';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, Center, Environment, ContactShadows } from '@react-three/drei';
import * as THREE from 'three';

function StitchMesh({ dadosMatriz, threadWidth, stitchProgress = 100 }) {
    const meshRef = useRef();

    const { instanceCount, matrices, colorArray } = useMemo(() => {
        const dummy = new THREE.Object3D();
        const mats = [];
        const colors = [];
        let count = 0;
        const colorObj = new THREE.Color();

        const palette = [];
        if (Array.isArray(dadosMatriz?.colors) && dadosMatriz.colors.length > 0) {
            dadosMatriz.colors.forEach(c => {
                palette.push(typeof c === 'string' ? c : (c?.hex || '#1b4b5a'));
            });
        }
        if (palette.length === 0) palette.push('#1b4b5a');

        const fullPalette = Array.isArray(dadosMatriz?.colorPalette) && dadosMatriz.colorPalette.length > 0
            ? dadosMatriz.colorPalette
            : palette;

        (Array.isArray(dadosMatriz?.fios) ? dadosMatriz.fios : []).forEach((fioObj) => {
            const pts = Array.isArray(fioObj) ? fioObj : fioObj.points;
            if (!pts || pts.length < 6) return;

            const stitchType = fioObj.type || 'auto';
            let widthMul = 1.0;
            if (stitchType === 'satin') widthMul = 1.45;
            else if (stitchType === 'tatami') widthMul = 1.1;
            else if (stitchType === 'underlay') widthMul = 0.55;
            else if (stitchType === 'run') widthMul = 0.65;

            const cIdx = fioObj.colorIdx || 0;
            const hexColor = fullPalette[cIdx % fullPalette.length] || '#1b4b5a';
            colorObj.set(hexColor);

            for (let i = 0; i < pts.length - 3; i += 3) {
                const x1 = pts[i], y1 = pts[i + 1], z1 = pts[i + 2];
                const x2 = pts[i + 3], y2 = pts[i + 4], z2 = pts[i + 5];

                const dx = x2 - x1, dy = y2 - y1, dz = z2 - z1;
                const length = Math.sqrt(dx * dx + dy * dy + dz * dz);
                if (length < 0.01) continue;

                const zOffset = stitchType === 'underlay' ? -0.15 : 0;
                dummy.position.set(x1 + dx / 2, y1 + dy / 2, z1 + dz / 2 + zOffset);
                dummy.quaternion.setFromUnitVectors(
                    new THREE.Vector3(0, 1, 0),
                    new THREE.Vector3(dx, dy, dz).normalize()
                );
                const fw = (threadWidth / 10) * widthMul;
                dummy.scale.set(fw, length, fw);
                dummy.updateMatrix();
                mats.push(dummy.matrix.clone());
                colors.push(colorObj.r, colorObj.g, colorObj.b);
                count++;
            }
        });

        return { instanceCount: count, matrices: mats, colorArray: new Float32Array(colors) };
    }, [dadosMatriz, threadWidth]);

    useEffect(() => {
        if (meshRef.current && instanceCount > 0) {
            for (let i = 0; i < instanceCount; i++) {
                meshRef.current.setMatrixAt(i, matrices[i]);
            }
            meshRef.current.instanceMatrix.needsUpdate = true;
            meshRef.current.geometry.setAttribute(
                'color',
                new THREE.InstancedBufferAttribute(colorArray, 3)
            );
        }
    }, [instanceCount, matrices, colorArray]);

    useEffect(() => {
        if (meshRef.current) {
            const pct = Math.max(0, Math.min(100, stitchProgress ?? 100));
            meshRef.current.count = Math.round((instanceCount * pct) / 100);
        }
    }, [instanceCount, stitchProgress]);

    if (instanceCount === 0) return null;

    return (
        <instancedMesh ref={meshRef} args={[null, null, instanceCount]} castShadow receiveShadow>
            <cylinderGeometry args={[1, 1, 1, 8]} />
            <meshStandardMaterial
                vertexColors={true}
                roughness={0.22}
                metalness={0.12}
                envMapIntensity={1.2}
            />
        </instancedMesh>
    );
}

export default function EmbroideryViewer3D({
    dadosMatriz,
    shadowOpacity = 0.4,
    threadWidth = 2.0,
    lightIntensity = 1.5,
    stitchProgress = 100
}) {
    if (!dadosMatriz || !dadosMatriz.fios || dadosMatriz.fios.length === 0) {
        return (
            <div className="w-full h-full min-h-[400px] bg-transparent flex items-center justify-center rounded-lg text-slate-400">
                Waiting for embroidery data for 3D preview...
            </div>
        );
    }

    return (
        <div className="w-full h-full min-h-[400px] rounded-lg overflow-hidden bg-transparent">
            <Canvas
                camera={{ position: [0, 0, 80], fov: 50 }}
                shadows
                gl={{ antialias: true, powerPreference: 'high-performance' }}
                style={{ width: '100%', height: '100%' }}
            >
                <ambientLight intensity={0.5} />
                <directionalLight
                    position={[80, 120, 80]}
                    intensity={lightIntensity}
                    castShadow
                    shadow-mapSize={[2048, 2048]}
                />
                <directionalLight position={[-60, -40, 40]} intensity={lightIntensity * 0.25} />
                <Environment preset="studio" />
                <OrbitControls makeDefault minDistance={5} maxDistance={500} />
                <Center>
                    <StitchMesh
                        dadosMatriz={dadosMatriz}
                        threadWidth={threadWidth}
                        stitchProgress={stitchProgress}
                    />
                </Center>
                <ContactShadows
                    position={[0, -20, 0]}
                    opacity={shadowOpacity}
                    scale={200}
                    blur={2}
                    far={50}
                />
            </Canvas>
        </div>
    );
}
