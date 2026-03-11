from PIL import Image

import argparse
import time
import math
import pyperclip
import re

FILTER_PATTERN = r"[,'\[\]\n ]"

parser = argparse.ArgumentParser(description='Converts images to Arcade Makecode closest representations. Depending on colour pallet. Works off default.')
parser.add_argument('i', type=str, nargs='+', help='Path to image. image=path')
#optional.add_argument("m", type=int, help="Image distance modes.")
args = parser.parse_args()

currentMode = 3
floydDithering = True
#if len(args.m) != 0:
#    currentMode = args.m[0]


colourDict = {
    "1": (255, 255, 255),
    "2": (255, 33, 33),
    "3": (255, 147, 196),
    "4": (255, 129, 53),
    "5": (255, 246, 9),
    "6": (36, 156, 163),
    "7": (120, 220, 82),
    "8": (0, 63, 173),
    "9": (135, 242, 255),
    "a": (142, 46, 196),
    "b": (164, 131, 159),
    "c": (92, 64, 108),
    "d": (229, 205, 196),
    "e": (145, 70, 61),
    "f": (0, 0, 0),
}

imageFile = Image.open(args.i[1]).convert("RGB")
width , height = imageFile.size
pixels = imageFile.load()

craigFormulaRed = 0.3
craigFormulaGreen = 0.59
craigFormulaBlue = 0.11

def clamp(v):
    return max(0, min(255, int(v)))

def calcDistance(c1, c2, mode=0):
    match mode:
        case 0: # Traditional distance. By Me.
            return (
                (c1[0]-c2[0])**2 +
                (c1[1]-c2[1])**2 +
                (c1[2]-c2[2])**2
            )
        case 1: # Weighted RGB distance By AI
            r = c1[0] - c2[0]
            g = c1[1] - c2[1]
            b = c1[2] - c2[2]
            return 2*r*r + 4*g*g + 3*b*b
        case 2: # Red mean By AI
            r1,g1,b1 = c1
            r2,g2,b2 = c2

            rmean = (r1 + r2) / 2
            r = r1 - r2
            g = g1 - g2
            b = b1 - b2

            return ((512+rmean)*r*r)/256 + 4*g*g + ((767-rmean)*b*b)/256
        case 3: # Craig Formula By Me.
            return (
                math.pow((c1[0] - c2[0]) * craigFormulaRed, 2) + 
                math.pow((c1[1] - c2[1]) * craigFormulaGreen, 2) + 
                math.pow((c1[2] - c2[2]) * craigFormulaBlue, 2) 
            )
        case 4: # Manhatten Distance By AI
            return (
                abs(c1[0]-c2[0]) +
                abs(c1[1]-c2[1]) +
                abs(c1[2]-c2[2])
            )
        case 5: # Luminance weighted RGB By AI
            r = c1[0]-c2[0]
            g = c1[1]-c2[1]
            b = c1[2]-c2[2]

            lum1 = 0.2126*c1[0] + 0.7152*c1[1] + 0.0722*c1[2]
            lum2 = 0.2126*c2[0] + 0.7152*c2[1] + 0.0722*c2[2]

            lumDiff = lum1 - lum2

            return r*r + g*g + b*b + lumDiff*lumDiff

def closestColour(targetColour):
    closest = (0,0,0,0)
    closestKey = "."
    closestDistance = 10000

    for key, palletColour in colourDict.items():
        dist = calcDistance(targetColour, palletColour, currentMode)

        if dist < closestDistance:
            closestDistance = dist
            closest = palletColour
            closestKey = key

    return (closestKey, closest)

newImage = Image.new(mode="RGB", size=(width, height), color=(0, 0, 0))
imageCharacterArray = []

for y in range(height):
    for x in range(width):
        pixel = pixels[x,y]

        if floydDithering:# Dithering implemented by AI.
            key, newColour = closestColour(pixel)

            imageCharacterArray.append(key)
            newImage.putpixel((x,y), newColour)

            err = (
                pixel[0] - newColour[0],
                pixel[1] - newColour[1],
                pixel[2] - newColour[2]
            )

            def add_error(px, py, factor):
                if 0 <= px < width and 0 <= py < height:

                    r,g,b = pixels[px,py]

                    pixels[px,py] = (
                        clamp(r + err[0]*factor),
                        clamp(g + err[1]*factor),
                        clamp(b + err[2]*factor)
                    )

            add_error(x+1, y,   7/16)
            add_error(x-1, y+1, 3/16)
            add_error(x,   y+1, 5/16)
            add_error(x+1, y+1, 1/16)
        else:
            if len(pixel) == 4 and pixel[3] == 0:
                newImage.putpixel((x,y), (0,0,0,0))
                imageCharacterArray.append(".")
                continue

            targetColour = pixel[:3]
            result = closestColour(targetColour)
            newColour = result[1]
            imageCharacterArray.append(result[0]) 

            newImage.putpixel((x, y), newColour)

cleanString = re.sub(FILTER_PATTERN, "", str(imageCharacterArray))

rebuild = ""
finished = False
counter = 1
index = 0
while not finished:
    if counter == width + 1:
        rebuild = rebuild + "\n"
        counter = 0
    else:
        rebuild = rebuild + cleanString[index].strip()
        index+=1
    
    if index >= len(cleanString):
        break

    counter+=1

print(rebuild.strip(), "\n\n")
pyperclip.copy(f"img`{rebuild.strip()}`")
newImage.show()



