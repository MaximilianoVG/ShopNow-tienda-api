<?php

header("Content-Type: application/json");

// ===== CONFIG =====
$archivo = __DIR__ . "/../data/productos.csv";

// ===== FUNCIONES =====
function leer_productos($archivo) {
    if (!file_exists($archivo)) {
        file_put_contents($archivo, "id_producto,nombre,precio,stock,categoria,activo\n");
    }

    $productos = [];
    $file = fopen($archivo, "r");

    $headers = fgetcsv($file);

    while (($row = fgetcsv($file)) !== false) {
        $producto = array_combine($headers, $row);

        $producto["id_producto"] = (int)$producto["id_producto"];
        $producto["precio"] = (float)$producto["precio"];
        $producto["stock"] = (int)$producto["stock"];
        $producto["activo"] = $producto["activo"] === "1" || $producto["activo"] === "True";

        $producto["categoria"] = $producto["categoria"] ?: "General";

        $productos[] = $producto;
    }

    fclose($file);
    return $productos;
}

function guardar_productos($archivo, $productos) {
    $file = fopen($archivo, "w");

    fputcsv($file, ["id_producto","nombre","precio","stock","categoria","activo"]);

    foreach ($productos as $p) {
        fputcsv($file, $p);
    }

    fclose($file);
}

// ===== ROUTER SIMPLE =====
$method = $_SERVER["REQUEST_METHOD"];
$uri = $_SERVER["REQUEST_URI"];

// ===== GET /v2/productos =====
if ($method === "GET" && strpos($uri, "/v2/productos") !== false) {

    $productos = leer_productos($archivo);
    $activos = [];

    foreach ($productos as $p) {
        if ($p["activo"]) {
            $p["disponible"] = $p["stock"] > 0;
            $activos[] = $p;
        }
    }

    echo json_encode([
        "total_productos" => count($activos),
        "productos" => $activos
    ]);
    exit;
}

// ===== POST /v2/productos =====
if ($method === "POST" && strpos($uri, "/v2/productos") !== false) {

    $data = json_decode(file_get_contents("php://input"), true);

    if (strlen($data["nombre"]) < 3) {
        http_response_code(400);
        echo json_encode(["detail" => "Nombre muy corto"]);
        exit;
    }

    if ($data["precio"] <= 0) {
        http_response_code(400);
        echo json_encode(["detail" => "Precio inválido"]);
        exit;
    }

    if ($data["stock"] < 0) {
        http_response_code(400);
        echo json_encode(["detail" => "Stock inválido"]);
        exit;
    }

    $productos = leer_productos($archivo);

    foreach ($productos as $p) {
        if ($p["activo"] && strtolower(trim($p["nombre"])) == strtolower(trim($data["nombre"]))) {
            http_response_code(400);
            echo json_encode(["detail" => "El producto ya existe"]);
            exit;
        }
    }

    $nuevo_id = 1;
    if (count($productos) > 0) {
        $ids = array_column($productos, "id_producto");
        $nuevo_id = max($ids) + 1;
    }

    $nuevo = [
        "id_producto" => $nuevo_id,
        "nombre" => trim($data["nombre"]),
        "precio" => $data["precio"],
        "stock" => $data["stock"],
        "categoria" => $data["categoria"] ?? "General",
        "activo" => true
    ];

    $productos[] = $nuevo;
    guardar_productos($archivo, $productos);

    http_response_code(201);
    echo json_encode([
        "mensaje" => "Producto creado correctamente",
        "producto" => $nuevo
    ]);
    exit;
}

// ===== PATCH /v2/productos =====
if ($method === "PATCH" && strpos($uri, "/v2/productos") !== false) {

    $data = json_decode(file_get_contents("php://input"), true);
    $productos = leer_productos($archivo);

    foreach ($productos as &$p) {
        if ($p["id_producto"] == $data["id_producto"] && $p["activo"]) {

            if (isset($data["nombre"])) {
                if (strlen($data["nombre"]) < 3) {
                    http_response_code(400);
                    echo json_encode(["detail" => "Nombre muy corto"]);
                    exit;
                }
                $p["nombre"] = $data["nombre"];
            }

            if (isset($data["precio"])) {
                if ($data["precio"] <= 0) {
                    http_response_code(400);
                    echo json_encode(["detail" => "Precio inválido"]);
                    exit;
                }
                $p["precio"] = $data["precio"];
            }

            if (isset($data["stock"])) {
                if ($data["stock"] < 0) {
                    http_response_code(400);
                    echo json_encode(["detail" => "Stock inválido"]);
                    exit;
                }
                $p["stock"] = $data["stock"];
            }

            if (isset($data["categoria"])) {
                $p["categoria"] = $data["categoria"];
            }

            guardar_productos($archivo, $productos);

            echo json_encode([
                "mensaje" => "Producto actualizado correctamente",
                "producto" => $p
            ]);
            exit;
        }
    }

    http_response_code(404);
    echo json_encode(["detail" => "Producto no encontrado"]);
    exit;
}

// ===== DELETE /v2/productos =====
if ($method === "DELETE" && strpos($uri, "/v2/productos") !== false) {

    $data = json_decode(file_get_contents("php://input"), true);
    $productos = leer_productos($archivo);

    foreach ($productos as &$p) {
        if ($p["id_producto"] == $data["id_producto"]) {

            if (!$p["activo"]) {
                http_response_code(400);
                echo json_encode(["detail" => "El producto ya está inactivo"]);
                exit;
            }

            $p["activo"] = false;
            guardar_productos($archivo, $productos);

            echo json_encode([
                "mensaje" => "Producto eliminado",
                "producto" => $p
            ]);
            exit;
        }
    }

    http_response_code(404);
    echo json_encode(["detail" => "Producto no encontrado"]);
}