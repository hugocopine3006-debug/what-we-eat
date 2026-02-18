import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TextInput,
  TouchableOpacity,
  ScrollView,
  Alert,
  KeyboardAvoidingView,
  Platform,
} from 'react-native';
import { router } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useIngredientsStore } from '../src/store/ingredientsStore';
import { Colors } from '../src/constants/colors';
import { Ionicons } from '@expo/vector-icons';
import * as Haptics from 'expo-haptics';

const COMMON_INGREDIENTS = [
  'eggs', 'butter', 'milk', 'cheese', 'chicken', 'beef', 'pork',
  'rice', 'pasta', 'bread', 'onion', 'garlic', 'tomato', 'potato',
  'carrot', 'broccoli', 'spinach', 'lettuce', 'pepper', 'salt',
  'olive oil', 'flour', 'sugar', 'lemon', 'mushroom', 'bacon',
];

export default function IngredientsScreen() {
  const {
    ingredients,
    addIngredient,
    removeIngredient,
    saveIngredients,
    fetchIngredients,
    generateRecipes,
    isLoading,
  } = useIngredientsStore();
  
  const [searchText, setSearchText] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    fetchIngredients();
  }, []);

  const handleAddIngredient = (ingredient: string) => {
    const trimmed = ingredient.trim().toLowerCase();
    if (trimmed && !ingredients.includes(trimmed)) {
      addIngredient(trimmed);
      Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    }
    setSearchText('');
  };

  const handleRemoveIngredient = (ingredient: string) => {
    removeIngredient(ingredient);
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
  };

  const handleFindRecipes = async () => {
    if (ingredients.length === 0) {
      Alert.alert('No Ingredients', 'Please add at least one ingredient to find recipes.');
      return;
    }

    try {
      setIsSaving(true);
      await saveIngredients();
      await generateRecipes();
      router.push('/recipes');
    } catch (error: any) {
      Alert.alert('Error', error.message || 'Failed to generate recipes');
    } finally {
      setIsSaving(false);
    }
  };

  const filteredCommonIngredients = COMMON_INGREDIENTS.filter(
    (ing) =>
      ing.includes(searchText.toLowerCase()) &&
      !ingredients.includes(ing)
  );

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <KeyboardAvoidingView
        style={styles.keyboardView}
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      >
        {/* Header */}
        <View style={styles.header}>
          <TouchableOpacity
            style={styles.backButton}
            onPress={() => router.back()}
          >
            <Ionicons name="arrow-back" size={24} color={Colors.text} />
          </TouchableOpacity>
          <Text style={styles.title}>My Ingredients</Text>
          <View style={styles.placeholder} />
        </View>

        {/* Search Bar */}
        <View style={styles.searchContainer}>
          <Ionicons name="search" size={20} color={Colors.textLight} />
          <TextInput
            style={styles.searchInput}
            placeholder="Search or add ingredient..."
            placeholderTextColor={Colors.textLight}
            value={searchText}
            onChangeText={setSearchText}
            onSubmitEditing={() => handleAddIngredient(searchText)}
            returnKeyType="done"
          />
          {searchText ? (
            <TouchableOpacity onPress={() => handleAddIngredient(searchText)}>
              <Ionicons name="add-circle" size={24} color={Colors.primary} />
            </TouchableOpacity>
          ) : null}
        </View>

        <ScrollView
          style={styles.scrollView}
          showsVerticalScrollIndicator={false}
          keyboardShouldPersistTaps="handled"
        >
          {/* Added Ingredients */}
          {ingredients.length > 0 && (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>
                Added Ingredients ({ingredients.length})
              </Text>
              <View style={styles.chipContainer}>
                {ingredients.map((ingredient) => (
                  <TouchableOpacity
                    key={ingredient}
                    style={styles.selectedChip}
                    onPress={() => handleRemoveIngredient(ingredient)}
                  >
                    <Text style={styles.selectedChipText}>{ingredient}</Text>
                    <Ionicons name="close" size={16} color={Colors.white} />
                  </TouchableOpacity>
                ))}
              </View>
            </View>
          )}

          {/* Common Ingredients */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Common Ingredients</Text>
            <View style={styles.chipContainer}>
              {filteredCommonIngredients.map((ingredient) => (
                <TouchableOpacity
                  key={ingredient}
                  style={styles.chip}
                  onPress={() => handleAddIngredient(ingredient)}
                >
                  <Ionicons name="add" size={16} color={Colors.primary} />
                  <Text style={styles.chipText}>{ingredient}</Text>
                </TouchableOpacity>
              ))}
            </View>
          </View>
        </ScrollView>

        {/* Find Recipes Button */}
        <View style={styles.footer}>
          <TouchableOpacity
            style={[
              styles.findButton,
              ingredients.length === 0 && styles.findButtonDisabled,
            ]}
            onPress={handleFindRecipes}
            disabled={ingredients.length === 0 || isSaving || isLoading}
          >
            {isSaving || isLoading ? (
              <Text style={styles.findButtonText}>Finding Recipes...</Text>
            ) : (
              <>
                <Ionicons name="search" size={20} color={Colors.white} />
                <Text style={styles.findButtonText}>
                  Find Recipes ({ingredients.length} ingredients)
                </Text>
              </>
            )}
          </TouchableOpacity>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  keyboardView: {
    flex: 1,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  backButton: {
    padding: 8,
  },
  title: {
    fontSize: 20,
    fontWeight: 'bold',
    color: Colors.text,
  },
  placeholder: {
    width: 40,
  },
  searchContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.surface,
    marginHorizontal: 20,
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderRadius: 12,
    gap: 8,
  },
  searchInput: {
    flex: 1,
    fontSize: 16,
    color: Colors.text,
  },
  scrollView: {
    flex: 1,
    paddingHorizontal: 20,
    marginTop: 16,
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.text,
    marginBottom: 12,
  },
  chipContainer: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  chip: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.secondary,
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 20,
    gap: 4,
  },
  chipText: {
    fontSize: 14,
    color: Colors.primary,
    fontWeight: '500',
    textTransform: 'capitalize',
  },
  selectedChip: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.primary,
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 20,
    gap: 6,
  },
  selectedChipText: {
    fontSize: 14,
    color: Colors.white,
    fontWeight: '500',
    textTransform: 'capitalize',
  },
  footer: {
    padding: 20,
    paddingBottom: Platform.OS === 'ios' ? 20 : 20,
  },
  findButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.primary,
    paddingVertical: 16,
    borderRadius: 12,
    gap: 8,
  },
  findButtonDisabled: {
    backgroundColor: Colors.textLight,
  },
  findButtonText: {
    color: Colors.white,
    fontSize: 16,
    fontWeight: '600',
  },
});
