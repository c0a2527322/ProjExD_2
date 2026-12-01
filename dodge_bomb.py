import os, sys, random, time, math
import pygame as pg


WIDTH, HEIGHT = 1100, 650
DELTA = {
        pg.K_UP: (0, -5),
        pg.K_DOWN: (0, +5),
        pg.K_LEFT: (-5, 0),
        pg.K_RIGHT: (+5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))

def check_bound(rct) -> tuple[bool, bool]:
    """
    rct: こうかとん or 爆弾のRect
    領域内: True／領域外: False
    """
    yoko, tate = True, True
    if rct.left < 0 or WIDTH < rct.right:
        yoko = False
    if rct.top < 0 or HEIGHT < rct.bottom:
        tate = False
    return yoko, tate

def game_over(screen: pg.Surface) -> None:
    """
    ゲームオーバー画面を描画する関数
    """
    go_img = pg.Surface((WIDTH, HEIGHT))
    go_img.set_alpha(200)  # 半透明に設定
    go_img.fill((0, 0, 0))  # 黒色で塗りつぶす

    go_font = pg.font.Font(None, 80)
    go_text = go_font.render("Game Over", True, (255, 255, 255))  # 白色で描画
    go_text_rct = go_text.get_rect(center=(WIDTH // 2, HEIGHT // 2))

    go_kk_img = pg.transform.rotozoom(pg.image.load("fig/8.png"), 0, 1.0)
    margin = 20  # 文字とこうかとんの余白
    left_kk_rct = go_kk_img.get_rect(right=go_text_rct.left - margin, centery=HEIGHT // 2)
    right_kk_rct = go_kk_img.get_rect(left=go_text_rct.right + margin, centery=HEIGHT // 2)

    screen.blit(go_img, (0, 0))  # 画面に描画
    screen.blit(go_text, go_text_rct)
    screen.blit(go_kk_img, left_kk_rct)   # 左側のこうかとん
    screen.blit(go_kk_img, right_kk_rct)  # 右側のこうかとん
    pg.display.update()
    time.sleep(5)

def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:
    """
    サイズの異なる爆弾Surfaceのリストと加速度のリストを返す関数
    引数：なし
    戻り値：タプル（爆弾Surfaceのリスト，加速度のリスト）
    """
    bb_imgs = []
    bb_accs = [a for a in range(1, 11)]  # 10段階の加速度リスト

    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))  # 黒い背景部分を透明にする
        bb_imgs.append(bb_img)
    return bb_imgs, bb_accs

def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:
    """
    移動量の合計値タプルに対応する向きの画像Surface辞書を返す関数
    引数：なし
    戻り値：辞書（キー：移動量タプル，値：画像Surface）
    """
    kk_img = pg.image.load("fig/3.png")  # 左向きの元画像
    kk_img_r = pg.transform.flip(kk_img, True, False)  # 左右反転（右向き）

    kk_dict = {
        (0, 0): pg.transform.rotozoom(kk_img, 0, 1.0),       # 押下なし
        (+5, 0): pg.transform.rotozoom(kk_img_r, 0, 1.0),    # 右
        (+5, -5): pg.transform.rotozoom(kk_img_r, 45, 1.0),  # 右上
        (0, -5): pg.transform.rotozoom(kk_img_r, 90, 1.0),   # 上
        (-5, -5): pg.transform.rotozoom(kk_img, -45, 1.0),   # 左上
        (-5, 0): pg.transform.rotozoom(kk_img, 0, 1.0),      # 左
        (-5, +5): pg.transform.rotozoom(kk_img, 45, 1.0),    # 左下
        (0, +5): pg.transform.rotozoom(kk_img_r, -90, 1.0),  # 下
        (+5, +5): pg.transform.rotozoom(kk_img_r, -45, 1.0), # 右下
    }
    return kk_dict

def calc_orientation(
    org: pg.Rect,
    dst: pg.Rect,
    current_xy: tuple[float, float]
) -> tuple[float, float]:
    """
    orgから見てdstがある方向ベクトルを算出し，ノルムが√50になるよう正規化して返す関数
    ただし，orgとdstの距離が300未満の場合は慣性としてcurrent_xyをそのまま返す
    引数1 org：移動元（爆弾）のRect
    引数2 dst：移動先（こうかとん）のRect
    引数3 current_xy：現在の移動方向ベクトル（vx, vy）
    戻り値：正規化後の方向ベクトル，またはcurrent_xyのタプル（vx, vy）
    """
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    norm = math.sqrt(dx ** 2 + dy ** 2)

    if norm < 300:  # 距離が300未満なら慣性で現在の方向を維持する
        return current_xy

    scale = math.sqrt(50) / norm
    return dx * scale, dy * scale

def main():
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")    
    kk_imgs = get_kk_imgs()  # こうかとんの画像を辞書で取得
    kk_img = kk_imgs[(0, 0)]  # 初期画像を設定
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200

    bb_imgs, bb_accs = init_bb_imgs()  # 爆弾の画像と加速度のリストを初期化
    bb_img = bb_imgs[0]
    bb_rct = bb_img.get_rect()
    bb_rct.centerx = random.randint(0, WIDTH)
    bb_rct.centery = random.randint(0, HEIGHT)
    vx, vy = +5, +5
    clock = pg.time.Clock()
    tmr = 0

    bb_imgs, bb_accs = init_bb_imgs()  # 爆弾の画像と加速度のリストを初期化
    while True:
        for event in pg.event.get():
            if event.type == pg.QUIT: 
                return
        screen.blit(bg_img, [0, 0]) 

        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for k, mv in DELTA.items(): #こうかとんが動く処理
            if key_lst[k]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        kk_rct.move_ip(sum_mv)
        kk_img = kk_imgs[tuple(sum_mv)]
        if check_bound(kk_rct) != (True, True):  # こうかとんが画面外に出ない処理
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])
        screen.blit(kk_img, kk_rct)

        # 時間経過に応じて爆弾のサイズと速度を更新
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))
        avx = vx * bb_accs[min(tmr // 500, 9)]
        avy = vy * bb_accs[min(tmr // 500, 9)]
        bb_img = bb_imgs[min(tmr // 500, 9)]
        bb_rct.width = bb_img.get_rect().width
        bb_rct.height = bb_img.get_rect().height

        bb_rct.move_ip(avx, avy)
        yoko, tate = check_bound(bb_rct)
        if not yoko:  # 横方向にはみ出ていたら反転
            vx *= -1
            bb_rct.move_ip(-avx, 0)  # 画面内に戻す
        if not tate:  # 縦方向にはみ出ていたら反転
            vy *= -1
            bb_rct.move_ip(0, -avy)  # 画面内に戻す
        screen.blit(bb_img, bb_rct)

        if kk_rct.colliderect(bb_rct):  # こうかとんと爆弾が重なったらゲームオーバー
            game_over(screen)
            return
        
        pg.display.update()
        tmr += 1
        clock.tick(60)

if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
