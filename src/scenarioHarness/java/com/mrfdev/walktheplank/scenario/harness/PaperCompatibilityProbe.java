package com.mrfdev.walktheplank.scenario.harness;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.util.List;
import java.util.Random;
import net.kyori.adventure.text.Component;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.Chest;
import org.bukkit.block.ShulkerBox;
import org.bukkit.block.structure.Mirror;
import org.bukkit.block.structure.StructureRotation;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.BlockStateMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.structure.Structure;
import org.bukkit.structure.StructureManager;
import org.bukkit.util.BlockVector;

/** Main-thread API round trips in the harness's already-validated disposable world. */
final class PaperCompatibilityProbe {
    private PaperCompatibilityProbe() {
    }

    static void verify() throws IOException {
        if (!Bukkit.isPrimaryThread()) {
            throw new IllegalStateException("Compatibility probe requires the primary thread");
        }
        World world = Bukkit.getWorlds().getFirst();
        Block block = world.getBlockAt(0, world.getMaxHeight() - 8, 0);
        StructureManager structures = Bukkit.getStructureManager();
        Structure original = capture(structures, block);
        NamespacedKey foreignKey = new NamespacedKey("third_party_fixture", "identity");
        try {
            ItemStack item = ItemStack.of(Material.DIAMOND, 7);
            item.editMeta(meta -> {
                meta.displayName(Component.text("Literal <fixture>"));
                meta.lore(List.of(Component.text("Preserve this lore")));
                meta.setEnchantmentGlintOverride(true);
                meta.getPersistentDataContainer().set(foreignKey, PersistentDataType.STRING, "nested-item");
            });
            ItemStack container = ItemStack.of(Material.SHULKER_BOX);
            BlockStateMeta meta = (BlockStateMeta) container.getItemMeta();
            ShulkerBox contents = (ShulkerBox) meta.getBlockState();
            contents.getInventory().setItem(0, item);
            contents.getPersistentDataContainer().set(foreignKey, PersistentDataType.INTEGER, 42);
            meta.setBlockState(contents);
            meta.getPersistentDataContainer().set(foreignKey, PersistentDataType.STRING, "container-item");
            container.setItemMeta(meta);
            if (!container.equals(ItemStack.deserializeBytes(container.serializeAsBytes()))) {
                throw new IllegalStateException("Container item/component/PDC byte round trip changed metadata");
            }

            block.setType(Material.CHEST, false);
            Chest chest = (Chest) block.getState();
            chest.getPersistentDataContainer().set(foreignKey, PersistentDataType.STRING, "tile-state");
            chest.getSnapshotInventory().setItem(0, container);
            if (!chest.update(true, false)) {
                throw new IllegalStateException("Could not commit fixture chest");
            }
            if (!container.equals(((Chest) block.getState()).getBlockInventory().getItem(0))) {
                throw new IllegalStateException("Fixture lost container item before structure capture");
            }
            byte[] snapshot;
            try (ByteArrayOutputStream output = new ByteArrayOutputStream()) {
                structures.saveStructure(output, capture(structures, block));
                snapshot = output.toByteArray();
            }
            block.setType(Material.STONE, false);
            Structure loaded = structures.loadStructure(new ByteArrayInputStream(snapshot));
            place(loaded, block);
            Chest restored = (Chest) block.getState();
            if (!"tile-state".equals(restored.getPersistentDataContainer()
                    .get(foreignKey, PersistentDataType.STRING))
                    || !container.equals(restored.getBlockInventory().getItem(0))) {
                throw new IllegalStateException("One-block structure lost tile, nested item or foreign PDC metadata");
            }
        } finally {
            place(original, block);
        }
    }

    private static Structure capture(StructureManager structures, Block block) {
        Structure structure = structures.createStructure();
        structure.fill(block.getLocation(), new BlockVector(1, 1, 1), false);
        return structure;
    }

    private static void place(Structure structure, Block block) {
        structure.place(block.getLocation(), false, StructureRotation.NONE, Mirror.NONE, 0, 1.0F, new Random(0));
    }
}
